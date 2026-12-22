# Cartógrafo

Exploración liminal en primera persona para PC, hecha con **Unity (URP)** y **Blender**.
Un edificio familiar cuyo uso resulta cada vez más difícil de explicar. Sin enemigos, sin
objetivos obligatorios: solo caminar, orientarse y descubrir.

> Estado: prototipo 0.x. El diseño completo y las decisiones de dirección están en
> [AGENTS.md](AGENTS.md) y en [Referencias/Documentos](Referencias/Documentos).

## Requisitos

| Herramienta | Versión |
|---|---|
| Unity | **6000.3.15f1** (Unity 6.3) con módulo *Windows Build Support* |
| Universal Render Pipeline | 17.3.0 (se instala sola al abrir el proyecto) |
| Blender | 4.4 (solo para editar o regenerar modelos) |
| Git + **Git LFS** | Imprescindible: los modelos y texturas van en LFS |

## Descargar el proyecto

```powershell
git lfs install
git clone https://github.com/Biithh/BG.git
```

Sin Git LFS solo se descargan "punteros" de texto y Unity mostrará los modelos vacíos.
Si eso pasa, entra en la carpeta y ejecuta `git lfs pull`.

Se descarga en una carpeta llamada `BG`. Luego, en **Unity Hub → Add → Add project from disk**, elige la carpeta clonada.
La primera apertura tarda: Unity regenera la carpeta `Library`.

## Jugar en el editor

Abre una escena de `Assets/Scenes` (la más reciente es `Nocturno09`) y pulsa **Play**.

- **WASD**: caminar · **Ratón**: mirar · **Mayús izq.**: correr
- **R**: volver al inicio · **Esc**: opciones y liberar el cursor

El menú **Cartografo** de la barra de Unity tiene los comandos de montaje y compilación
(por ejemplo *Compilar Windows x64*; la salida va a `Build/`, que no se sube al repositorio).

## Estructura

| Carpeta | Contenido |
|---|---|
| `Assets/Scenes` | Una escena por iteración (Edificio, Cartografo, Umbral, Induccion, Archivo04 … Nocturno09) |
| `Assets/Editor` | Scripts que montan cada escena a partir de los datos de Blender |
| `Assets/Scripts` | Código de juego (movimiento `Paseo.cs`, sonido, sectores…) |
| `Assets/Interior0X` | Mallas, materiales y luz generados para cada iteración |
| `Blender/` | Scripts de Python que generan la arquitectura y los `.blend` de cada revisión |
| `Referencias/` | Documentos de diseño e imágenes conceptuales |
| `Assets/Mapa` | El mapa del juego actual: escena `Mapa.unity`, luz horneada, texturas y sombreadores |

Los archivos `.bin` de `Blender/` son exportaciones intermedias y **no** están en el
repositorio: se regeneran ejecutando el script de la revisión correspondiente con Blender.

## Qué no está en el repositorio

- **Personajes Nathan y Sophia** (modelos de Renderpeople) y el **centro comercial**
  importado en la revisión 07: su licencia no permite publicarlos. Las escenas que los
  usan se abren igual, pero sin esos elementos. Si colaboras en el proyecto, pide los
  archivos a Axel por privado.
- Grabaciones de partidas, compilaciones (`Build/`), `Library/`, registros y copias
  de seguridad de Blender.

## Conectar Claude a Unity y Blender (MCP, opcional)

El proyecto ya incluye el paquete **MCP for Unity** (`com.coplaydev.unity-mcp`) en
`Packages/manifest.json`. Para que tu asistente (Claude, Cursor, VS Code…) controle
Unity y Blender:

1. Instala `uv`: `winget install --id=astral-sh.uv -e` y abre una terminal nueva.
2. **Blender**: `uvx mcp-for-blender setup` instala y activa el addon y configura tus
   clientes. Abre Blender, pulsa **N** en la vista 3D, pestaña **MCP for Blender** →
   *Connect*.
3. **Unity**: abre el proyecto, ve a **Window → MCP for Unity**, pulsa *Start Server*
   y luego *Configure All Detected Clients*. Para Claude Code a mano:
   `claude mcp add --transport http unityMCP http://localhost:8080/mcp`
4. Reinicia el asistente para que vea las nuevas herramientas.

## Colaborar

1. Crea una rama: `git checkout -b mi-cambio`
2. Haz commits pequeños y con mensaje claro.
3. `git push -u origin mi-cambio` y abre un *Pull Request* en GitHub.

Consejo: no editéis la misma escena `.unity` a la vez; Unity las fusiona mal.
Avisaos antes de tocar una escena o un `.blend`.

## Licencia

El código está bajo licencia [MIT](LICENSE). Los modelos, texturas, sonidos, renders y
documentos de diseño originales están bajo
[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.es):
se pueden usar y modificar citando el proyecto, sin fines comerciales y compartiendo
los cambios con la misma licencia.
