"""
Blender 5.2 Shader & Material Builders for ENGINEER.OS V7.

Creates:
  1. Mat_LuminousVoxel: dual-state shader reading INSTANCER attributes
     (inst_base_col, inst_emit_col, inst_emit_strength) so microvoxels shine as
     luminous energy sparks during flight and settle into rich, realistic PBR
     portrait colors once locked into the 3D sculpture.
  2. Environment materials: Dark Graphite metallic platform, subtle technical
     ring glow trim, dark studio grid floor, and holographic scan beam material.
"""

from __future__ import annotations

import bpy


def _clear_nodes(mat: bpy.types.Material):
    nt = mat.node_tree
    nt.nodes.clear()
    return nt


def build_voxel_material(name: str = "Mat_LuminousVoxel") -> bpy.types.Material:
    """Dual-state INSTANCER material blending luminous energy emission with PBR portrait color."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    nt = _clear_nodes(mat)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.54
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.08
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.28

    attr_base = nt.nodes.new("ShaderNodeAttribute")
    attr_base.attribute_type = "INSTANCER"
    attr_base.attribute_name = "inst_base_col"

    attr_emit_col = nt.nodes.new("ShaderNodeAttribute")
    attr_emit_col.attribute_type = "INSTANCER"
    attr_emit_col.attribute_name = "inst_emit_col"

    attr_emit_str = nt.nodes.new("ShaderNodeAttribute")
    attr_emit_str.attribute_type = "INSTANCER"
    attr_emit_str.attribute_name = "inst_emit_str"

    nt.links.new(attr_base.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(attr_emit_col.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(attr_emit_str.outputs["Fac"], bsdf.inputs["Emission Strength"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_solid_material(
    name: str,
    base_rgb: tuple[float, float, float],
    metallic: float = 0.85,
    roughness: float = 0.35,
    emit_rgb: tuple[float, float, float] | None = None,
    emit_strength: float = 0.0,
) -> bpy.types.Material:
    """Standard PBR or Emissive material for architectural platform & HUD hardware."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    nt = _clear_nodes(mat)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emit_rgb is not None:
        bsdf.inputs["Emission Color"].default_value = (*emit_rgb, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emit_strength
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def build_scan_beam_material(name: str = "Mat_ScanBeam") -> bpy.types.Material:
    """Subtle translucent holographic scanning ring/plane shader."""
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
    else:
        mat = bpy.data.materials.new(name)
    nt = _clear_nodes(mat)

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    trans = nt.nodes.new("ShaderNodeBsdfTransparent")
    emit = nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = (0.02, 0.92, 0.78, 1.0)
    emit.inputs["Strength"].default_value = 3.2
    val = nt.nodes.new("ShaderNodeValue")
    val.outputs[0].default_value = 0.0  # Animated from 0 -> 0.55 during Phase C

    nt.links.new(val.outputs[0], mix.inputs["Fac"])
    nt.links.new(trans.outputs["BSDF"], mix.inputs[1])
    nt.links.new(emit.outputs["Emission"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    mat.blend_method = "BLEND" if hasattr(mat, "blend_method") else "OPAQUE"
    return mat
