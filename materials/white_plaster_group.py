"""White Plaster (simple, distance-friendly) - Blender 4.x/5.x
One world-space Noise (detail 2) -> brightness mottling of Base Color. No bump, no Voronoi: cheap in EEVEE and
looks like weathered plaster from street/aerial distance. Uniform size on every object regardless of object scale.
Run in the Scripting tab: creates/updates node group + material "White Plaster", assigns to selected meshes.
Inputs: Base Color, Roughness (0.85), Scale (1 = ~4 m blotches), Variation (0.15 brightness spread)."""
import bpy
def add(N,t,x,y,**p):
    n=N.new(t); n.location=(x,y)
    for k,v in p.items(): setattr(n,k,v)
    return n
if 'White Plaster' not in bpy.data.node_groups:
    g=bpy.data.node_groups.new('White Plaster','ShaderNodeTree')
    g.interface.new_socket('Shader',in_out='OUTPUT',socket_type='NodeSocketShader')
    c=g.interface.new_socket('Base Color',in_out='INPUT',socket_type='NodeSocketColor'); c.default_value=(0.8,0.8,0.78,1)
    r=g.interface.new_socket('Roughness',in_out='INPUT',socket_type='NodeSocketFloat'); r.default_value=0.85; r.min_value=0; r.max_value=1; r.subtype='FACTOR'
    sc=g.interface.new_socket('Scale',in_out='INPUT',socket_type='NodeSocketFloat'); sc.default_value=1.0; sc.min_value=0.01; sc.max_value=100
# ---------- 3. simplified White Plaster group (in place: keeps Base Color / Roughness / Scale values) ----------
ng=bpy.data.node_groups['White Plaster']
keep={'Base Color','Roughness','Scale'}
for it in list(ng.interface.items_tree):
    if it.item_type=='SOCKET' and it.in_out=='INPUT' and it.name not in keep: ng.interface.remove(it)
if not any(i.name=='Variation' for i in ng.interface.items_tree):
    v=ng.interface.new_socket('Variation',in_out='INPUT',socket_type='NodeSocketFloat'); v.default_value=0.15; v.min_value=0; v.max_value=0.5; v.subtype='FACTOR'
order=['Base Color','Roughness','Scale','Variation']
for idx,nm in enumerate(order):
    it=[i for i in ng.interface.items_tree if i.item_type=='SOCKET' and i.in_out=='INPUT' and i.name==nm][0]
    ng.interface.move(it, idx+1)
for it in ng.interface.items_tree:
    if it.item_type=='SOCKET' and it.name=='Scale': it.description='Size multiplier of the plaster mottling (1 = ~4 m blotches)'
    if it.item_type=='SOCKET' and it.name=='Roughness': it.default_value=0.85
N,L=ng.nodes,ng.links; N.clear()
gi=add(N,'NodeGroupInput',-900,0); go=add(N,'NodeGroupOutput',500,0)
geo=add(N,'ShaderNodeNewGeometry',-900,300)
sc=add(N,'ShaderNodeMath',-700,-150,operation='DIVIDE'); sc.inputs[0].default_value=0.25; L.new(gi.outputs['Scale'],sc.inputs[1])
nz=add(N,'ShaderNodeTexNoise',-500,250,noise_dimensions='3D'); nz.inputs['Detail'].default_value=2.0; nz.inputs['Roughness'].default_value=0.5
L.new(geo.outputs['Position'],nz.inputs['Vector']); L.new(sc.outputs[0],nz.inputs['Scale'])
# value multiplier = 1 + (fac-0.5)*2*Variation
s1=add(N,'ShaderNodeMath',-300,250,operation='SUBTRACT'); s1.inputs[1].default_value=0.5; L.new(nz.outputs['Fac'],s1.inputs[0])
s2=add(N,'ShaderNodeMath',-150,250,operation='MULTIPLY'); L.new(s1.outputs[0],s2.inputs[0])
s3=add(N,'ShaderNodeMath',-300,50,operation='MULTIPLY'); s3.inputs[1].default_value=2.0; L.new(gi.outputs['Variation'],s3.inputs[0]); L.new(s3.outputs[0],s2.inputs[1])
s4=add(N,'ShaderNodeMath',0,250,operation='ADD'); s4.inputs[1].default_value=1.0; L.new(s2.outputs[0],s4.inputs[0])
hsv=add(N,'ShaderNodeHueSaturation',150,150); L.new(gi.outputs['Base Color'],hsv.inputs['Color']); L.new(s4.outputs[0],hsv.inputs['Value'])
b=add(N,'ShaderNodeBsdfPrincipled',300,0); go.location=(650,0)
L.new(hsv.outputs['Color'],b.inputs['Base Color']); L.new(gi.outputs['Roughness'],b.inputs['Roughness'])
L.new(b.outputs['BSDF'],go.inputs['Shader'])

try: ng.asset_mark()
except Exception: pass
mat=bpy.data.materials.get('White Plaster') or bpy.data.materials.new('White Plaster')
mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
gn=nt.nodes.new('ShaderNodeGroup'); gn.node_tree=ng; gn.width=240
o=nt.nodes.new('ShaderNodeOutputMaterial'); o.location=(350,0); nt.links.new(gn.outputs['Shader'],o.inputs['Surface'])
for ob in (getattr(bpy.context,'selected_objects',None) or []):
    if ob.type=='MESH':
        if ob.data.materials: ob.data.materials[0]=mat
        else: ob.data.materials.append(mat)
print('White Plaster (simple) ready')
