"""Utilidades de civiles.py para vestir a una persona dentro de Blender.

Coordenadas del cuerpo: x derecha, y arriba, z delante (metros).
"""
import bmesh
import bpy
import numpy as np
from mathutils import Vector


def B(p):
    """Del juego a Blender."""
    p = np.asarray(p, float)
    return p[..., [0, 2, 1]]


def malla(nombre, v, caras, mat, uv=None, suave=True):
    """`v` y `caras` en los ejes del juego, con las caras ya al derecho para Blender."""
    m = bpy.data.meshes.new(nombre)
    m.from_pydata(B(v).tolist(), [], [list(map(int, c)) for c in caras])
    o = bpy.data.objects.new(nombre, m)
    bpy.context.collection.objects.link(o)
    m.materials.append(mat)
    if uv is not None:
        capa = m.uv_layers.new(name='UVMap')
        i = np.empty(len(m.loops), np.int32)
        m.loops.foreach_get('vertex_index', i)
        capa.data.foreach_set('uv', np.asarray(uv, np.float32)[i].ravel())
    if suave:
        m.polygons.foreach_set('use_smooth', [True] * len(m.polygons))
    m.update()
    return o


def aplicar(o):
    g = bpy.context.evaluated_depsgraph_get()
    m = bpy.data.meshes.new_from_object(o.evaluated_get(g))
    o.modifiers.clear()
    o.data = m
    return o


class Tela:
    """Una prenda ya hecha, para coserle piezas encima."""
    def __init__(self, arbol):
        self.arbol = arbol

    def delante(self, x, y):
        """Punto de la bata que se ve de frente en (x, y)."""
        g = self.arbol.ray_cast(Vector((x, 1.0, y)), Vector((0, -1, 0)))
        return None if g[0] is None else (g[0].y, Vector((g[1].x, g[1].z, g[1].y)))

    def parche(self, borde, alza, paso=.012, grueso=.004):
        """Pieza de tela cosida encima: el polígono `borde` (x, y) proyectado sobre la bata."""
        bm = bmesh.new()
        bm.faces.new([bm.verts.new((x, y, 0)) for x, y in borde])
        for eje, k in ((0, 0), (1, 1)):
            a = [p[k] for p in borde]
            c = min(a) + paso
            while c < max(a):
                n = Vector((1, 0, 0)) if eje == 0 else Vector((0, 1, 0))
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * c, plane_no=n)
                c += paso
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        plano = [tuple(x.co[:2]) for x in bm.verts]
        for i, x in enumerate(bm.verts):
            x.index = i
        caras = [[x.index for x in f.verts] for f in bm.faces]
        filo = [[x.index for x in e.verts] for e in bm.edges if e.is_boundary]
        bm.free()
        zs = []
        for x, y in plano:
            g = self.delante(x, y)
            zs.append(g[0] if g else 0)
        arriba = np.array([(x, y, z + alza + grueso) for (x, y), z in zip(plano, zs)])
        abajo = np.array([(x, y, z + alza - .004) for (x, y), z in zip(plano, zs)])
        n = len(plano)
        v = np.concatenate([arriba, abajo])
        c = []
        for f in caras:                              # de cara a +z del juego (+y de Blender)
            a, b, d = (arriba[i] for i in f)
            if np.cross((b - a)[[0, 2, 1]], (d - a)[[0, 2, 1]])[1] < 0:
                f = f[::-1]
            c.append(f)
        for a, b in filo:
            c += [[a, b, b + n], [a, b + n, a + n], [b, a, b + n], [a, a + n, b + n]][:2]
        return v, c
