"""Rename Agargaon buildings and write one self-contained .blend per building.

Run from the AgargaonMap folder (Blender closes itself when done):

  "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" -b Agargaon_fixed_v17.blend -P buildings\\split_buildings.py

Writes  <map>_renamed.blend  next to the map, and  buildings\\<Name>.blend  per building.
Building files have rotation reset to 0; the map angle is stored as "map_rotation_z_deg".
The opened map is never overwritten. Objects missing from the map are reported and skipped.
"""
import math
import os
import bpy
from mathutils import Vector

# old object name -> (new name, real-life building or None)
BUILDINGS = {
    "Cube.044":     ("Parishankhyan_Bhaban_BBS", "Parishankhyan Bhaban, Bangladesh Bureau of Statistics"),
    "Cube.053":     ("Bangladesh_Public_Service_Commission", "Bangladesh Public Service Commission Secretariat"),
    "UGC_Building": ("UGC_Bhaban", "UGC Bhaban, University Grants Commission of Bangladesh"),
    "Cube.015":     ("NILG_Bhaban", "National Institute of Local Government, admin building"),
    "Cube.055":     ("ICT_Tower_BCC_Bhaban", "ICT Tower / BCC Bhaban, Bangladesh Computer Council"),
    "Cube.056":     ("Nirbachan_Bhaban_Election_Commission", "Nirbachan Bhaban, Bangladesh Election Commission"),
    "Cube.018":     ("SIBL_Building", "SIBL building, Begum Rokeya Sarani (name from project refs, not confirmed)"),
    "School":       ("School_Building", None),
    "Cube.030":     ("Staff_Quarter_Long_Block", None),
    "Cube.022":     ("Staff_Quarter_Medium_Block", None),
    "Cube.014":     ("Staff_Quarter_Small_Block", None),
}

SRC = bpy.data.filepath
ROOT = os.path.dirname(SRC)
OUT = os.path.join(ROOT, "buildings")


def rename_all():
    """Rename objects and their mesh data; return {new name: object}."""
    done = {}
    for old, (new, real) in BUILDINGS.items():
        ob = bpy.data.objects.get(old) or bpy.data.objects.get(new)
        if ob is None:
            print(f"SKIP {old}: not in this map")
            continue
        ob.name = new
        ob.data.name = new
        ob["old_name"] = old
        if real:
            ob["real_name"] = real
        done[new] = ob
    return done


def frame_views(ob):
    """Point every 3D viewport at the building, in Solid mode.

    Material Preview compiles EEVEE shaders on load, which can crash weak GPUs or old drivers.
    """
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    centre = sum(pts, Vector()) / 8
    radius = max((p - centre).length for p in pts)
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.region_3d.view_location = centre
                    space.region_3d.view_distance = radius * 3
                    space.clip_end = max(space.clip_end, radius * 20)
                    space.shading.type = 'SOLID'


def isolate(name):
    """Strip the open map down to one building plus the sun and sky, all data local."""
    ob = rename_all()[name]
    suns = [o for o in bpy.data.objects if o.type == 'LIGHT']
    scene = bpy.context.scene
    for o in list(bpy.data.objects):
        if o is not ob and o not in suns:
            bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for label, objs in ((name, [ob]), ("Preview_Light", suns)):
        col = bpy.data.collections.new(label)
        scene.collection.children.link(col)
        for o in objs:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
    ob.hide_viewport = ob.hide_render = False
    # "Smooth by Angle" is linked from the Blender install; copy it in so the file stands alone
    for m in ob.modifiers:
        if m.type == 'NODES' and m.node_group and m.node_group.library:
            m.node_group.make_local()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    for im in list(bpy.data.images):
        if im.source == 'FILE' and not im.packed_file:
            im.pack()
    # straighten the building; the map angle is kept so it can be placed back
    ob["map_rotation_z_deg"] = round(math.degrees(ob.rotation_euler.z), 4)
    ob.rotation_euler = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    frame_views(ob)


def main():
    os.makedirs(OUT, exist_ok=True)
    names = list(rename_all())
    renamed = os.path.splitext(SRC)[0] + "_renamed.blend"
    bpy.ops.wm.save_as_mainfile(filepath=renamed, compress=True, copy=True)
    print("MAP ", renamed)
    for name in names:
        bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False)
        isolate(name)
        path = os.path.join(OUT, name + ".blend")
        bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, relative_remap=True)
        print("FILE", path)


main()
