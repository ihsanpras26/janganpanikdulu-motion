"""Auto-start MCP for Blender socket server once UI context is ready."""
import bpy


def _ensure_mcp_server():
    scene = getattr(bpy.context, "scene", None)
    if scene is None:
        return 0.5

    if hasattr(scene, "blendermcp_auto_start_server"):
        scene.blendermcp_auto_start_server = True
    if hasattr(scene, "blendermcp_use_sketchfab"):
        scene.blendermcp_use_sketchfab = True

    server = getattr(bpy.types, "blendermcp_server", None)
    if server is not None and server.is_serving():
        print("[JPD] MCP for Blender server already serving on port", scene.blendermcp_port)
        return None

    try:
        res = bpy.ops.blendermcp.start_server()
        print("[JPD] blendermcp.start_server() ->", res, "port=", getattr(scene, "blendermcp_port", 9876))
    except Exception as exc:
        print("[JPD] Retrying MCP server start:", exc)
        return 1.0
    return None


if not bpy.app.background:
    bpy.app.timers.register(_ensure_mcp_server, first_interval=0.8)
