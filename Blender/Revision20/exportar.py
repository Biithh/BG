UNITY = HERE / 'Intercambio'
def export_unity():
    UT = UNITY / 'Texturas'; UT.mkdir(parents=True, exist_ok=True)
    done = {}
    def px(im):
        a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
        return a.reshape(im.size[1], im.size[0], 4)
    def write_png(name, arr):
        h_, w_ = arr.shape[:2]; im = bpy.data.images.new(name, w_, h_, alpha=True, float_buffer=False)
        im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel())
        im.filepath_raw = str(UT / name); im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
        return name
    def copy(im):
        """Copia la imagen a Assets; las EXR se pasan a PNG de 8 bits."""
        if im.name in done: return done[im.name]
        src = Path(bpy.path.abspath(im.filepath)) if im.filepath else None
        if src and src.exists() and src.suffix.lower() in ('.png', '.jpg', '.jpeg'):
            dst = UT / src.name
            if not dst.exists() or dst.read_bytes()!=src.read_bytes(): dst.write_bytes(src.read_bytes())
            done[im.name] = src.name
        else:
            a = px(im); a[..., 3] = 1; done[im.name] = write_png(Path(im.name).stem + '.png', np.clip(a, 0, 1))
        return done[im.name]
    def upstream(sock):
        """Primera imagen conectada aguas arriba de una entrada."""
        if not sock.is_linked: return None
        stack = [sock.links[0].from_node]; seen = set()
        while stack:
            n = stack.pop()
            if n in seen: continue
            seen.add(n)
            if n.type == 'TEX_IMAGE' and n.image: return n
            for i in n.inputs:
                if i.is_linked and i.type != 'VECTOR': stack.append(i.links[0].from_node)
        return None
    def canal(sock):
        """Canal de la textura que alimenta una entrada (las empaquetadas llevan rugosidad en G y metal en B)."""
        while sock.is_linked:
            l = sock.links[0]; n = l.from_node
            if n.type in ('SEPARATE_COLOR', 'SEPRGB'): return list(n.outputs).index(l.from_socket)
            if n.type == 'TEX_IMAGE': return 0
            sock = next((i for i in n.inputs if i.is_linked and i.type != 'VECTOR'), None)
            if sock is None: return 0
        return 0
    mats = {}
    used = {ms.material for o in S.objects if o.type == 'MESH' for ms in o.material_slots if ms.material}
    for m in used:
        p = principled(m.node_tree); rec = dict(name=m.name)
        bc = p.inputs['Base Color']; rec['color'] = list(bc.default_value)[:3]
        rec['rough'] = p.inputs['Roughness'].default_value; rec['metal'] = p.inputs['Metallic'].default_value
        rec['tile'] = 1 / m.get('tile', 1.0)
        bi = upstream(bc)
        if bi: rec['base'] = copy(bi.image); rec['color'] = [1, 1, 1]
        ri = upstream(p.inputs['Roughness']); mi = upstream(p.inputs['Metallic'])
        if ri or mi:
            r = px(ri.image)[..., canal(p.inputs['Roughness'])] * m.get('rough_mul', 1.0) if ri else np.full((8, 8), rec['rough'], np.float32)
            mt = px(mi.image)[..., canal(p.inputs['Metallic'])] if mi else np.full(r.shape, rec['metal'], np.float32)
            if mt.shape != r.shape: mt = np.full(r.shape, float(mt.mean()), np.float32)
            out = np.zeros(r.shape + (4,), np.float32); out[..., 0] = mt; out[..., 3] = 1 - np.clip(r, 0, 1)
            rec['ms'] = write_png(m.name + '_MS.png', out)
        nsock = p.inputs['Normal']
        if nsock.is_linked:
            nn = nsock.links[0].from_node
            img = upstream(nn.inputs['Color']) if nn.type == 'NORMAL_MAP' else (upstream(nn.inputs['Height']) if nn.type == 'BUMP' else None)
            if img: rec['normal' if nn.type == 'NORMAL_MAP' else 'height'] = copy(img.image)
            if nn.type == 'BUMP': rec['bump'] = nn.inputs['Strength'].default_value
        if 'pbr' in m:
            fd = PHD / 'Texturas' / f"{m['pbr']}_diff.jpg"; (UT / fd.name).write_bytes(fd.read_bytes()); rec['base'] = fd.name
            f = PHD / 'Texturas' / f"{m['pbr']}_ao.jpg"
            if f.exists():
                (UT / f.name).write_bytes(f.read_bytes()); rec['ao'] = f.name
        if m.name=='Moqueta':rec['base']=copy(bpy.data.images['Bucle'])
        es = p.inputs['Emission Strength'].default_value
        if es > 0 and not p.inputs['Emission Strength'].is_linked or m.name in ('Difusor', 'DifusorFrio'):
            rec['emission'] = [c * (es if es else 4.3) for c in list(p.inputs['Emission Color'].default_value)[:3]]
            if max(rec['emission']) < .01: del rec['emission']
        if p.inputs['Transmission Weight'].default_value > .5: rec['transparent'] = .18 if m.name != 'AguaReal' else .3
        if m.name=='Pantalla':rec['emission']=[1.32,1.52,1.73]
        ai = upstream(p.inputs['Alpha'])
        if ai: rec['cutout'] = copy(ai.image)
        mats[m.name] = rec
    # geometría: un único FBX con todo el nivel y sus muebles
    for o in S.objects: o.select_set(o.type == 'MESH' and not o.hide_render)
    bpy.ops.export_scene.fbx(filepath=str(UNITY / 'Backrooms20.fbx'), use_selection=True, object_types={'MESH'},
                             use_mesh_modifiers=True, mesh_smooth_type='FACE', use_tspace=False, path_mode='STRIP',
                             axis_forward='-Z', axis_up='Y', apply_scale_options='FBX_SCALE_ALL', bake_space_transform=True,
                             add_leaf_bones=False, use_custom_props=False, colors_type='NONE')
    lights = []
    for o in S.objects:
        if o.type != 'LIGHT': continue
        ld = o.data; R = o.matrix_world.to_3x3().normalized()
        lights.append(dict(type=ld.type, pos=list(o.matrix_world.translation), dir=list(R @ Vector((0, 0, -1))), up=list(R @ Vector((0, 1, 0))),
                           size=[getattr(ld, 'size', .1), getattr(ld, 'size_y', getattr(ld, 'size', .1))], energy=ld.energy, color=list(ld.color)))
    nivel = dict(leaves=LEAVES,spawn=list(mapa.SPAWN),mira=list(mapa.MIRA),lights=lights,colliders=COLL,materials=list(mats.values()),agua=mapa.AGUA,sonido=mapa.SONIDO,vado=mapa.VADO,zonas=ZONAS,rutas=RUTAS)
    (UNITY / 'Nivel20.json').write_text(json.dumps(nivel, default=list))
    (UNITY / 'Audio').mkdir(exist_ok=True)
    for w in (HERE / 'Audio').glob('*.wav'): (UNITY / 'Audio' / w.name).write_bytes(w.read_bytes())
    print('Exportado a Unity:', len(mats), 'materiales,', len(lights), 'luces,', len(COLL), 'colisiones')