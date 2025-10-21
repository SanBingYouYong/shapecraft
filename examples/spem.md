# Wrapper Methods

These wrapper methods are tested and preferred. If you are confident with other methods and grammar in Blender, you are free to use them too. 

The following methods are static methods in `Shapes` class and can be used directly with `Shapes.method(params)`. The tuples are in x-y-z order and z-axis points upward. Rotations are in radians, and for curve-based methods, `to_mesh` flag will convert them to mesh directly, `extrude` will give the shape some height, and `bevel_depth` will give extruded surface some thickness then smooth it. These methods return the reference to the new object. 
- **cube(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1))**: Generates a cube.
- **sphere(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), segments=32, rings=16)**: Creates a UV sphere with customizable segments and rings.
- **cylinder(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), vertices=32, depth=2)**: Adds a cylinder with adjustable vertex count and height.
- **cone(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), vertices=32, radius=1, depth=2)**: Creates a cone with specified base radius, height, and vertex count.
- **plane(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), size=2)**: Adds a plane with adjustable size.
- **bezier_curve(name, points, bevel_depth=0.0, extrude=0.0, fill_caps=False, to_mesh=True)**: Creates a 3D Bézier curve. `fill_caps` determines if the curve shape with bevel will have a closed top and bottom. 
- **circle(name, location=(0,0,0), radius=1.0, segments=32, bevel_depth=0.0, extrude=0.0, to_mesh=True)**: Generates a circular NURBS curve with specified `radius` and `segments` resolution.
- **polyline(name, points, closed=False, bevel_depth=0.0, extrude=0.0, fill_caps=False, to_mesh=True)**: Creates a polyline (straight-line segments). `closed` refers to whether the last point will be connected to the first point. `fill_caps`, again, determines if the polyline with bevel will have a closed top and bottom. 
- **text(name, text="Text", location=(0,0,0), size=1.0, align='CENTER', extrude=0.0, bevel_depth=0.0, to_mesh=True)**: Generates a 3D text object with `align` being 'LEFT', 'CENTER' or 'RIGHT'. 
- **pyramid(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), base_size=2, height=2)**: Constructs a square-based pyramid using vertex and face data.
- **capsule(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), radius=1, height=2, segments=32)**: Creates a capsule by combining spheres and a cylinder.
- **prism(name, position=(0,0,0), rotation=(0,0,0), scale=(1,1,1), sides=3, radius=1, height=2)**: Generates an n-sided prism by modifying a cylinder.

The following methods are static methods in `Modifiers` class, and you may use them directly with `Modifiers.method(params)`. The modifiers are immediately applied, and updated object reference is returned. Generally these can only be applied to mesh objects. 
- **boolean(obj_a, obj_b, operation='DIFFERENCE', remove=True)**: Performs a boolean operation ('INTERSECT', 'UNION', 'DIFFERENCE') on `obj_a` using `obj_b`. Returns reference to `obj_a`. If `remove` is True, `obj_b` is deleted afterward.
- **subdivision(obj, levels=2, render_levels=3)**: Adds a subdivision surface modifier to smooth an object. `levels` and `render_levels` control the number of subdivisions in viewport and final render respectively.
- **bevel(obj, width=0.1, segments=3, affect='EDGES')**: Adds a bevel modifier to round the edges of an object. `affect` controls whether to bevel `EDGES` or `VERTICES`.
- **array(obj, count=5, relative_offset=(1.2, 0, 0))**: Duplicates an object in a linear fashion using an array modifier.
- **mirror(obj, axis=(True, False, False), use_clip=True)**: Reflects an object across selected axes using a mirror modifier. `axis` determines whether to flip on X, Y or Z axis, and `use_clip` prevents vertices from moving past the mirror plane. 
- **curve(obj, curve_obj, deform_axis='POS_X')**: Bends an object along a curve using a curve modifier. `deform_axis` ranges from `POS_X` to `NEG_Z`. 
- **solidify(obj, thickness=0.2)**: Adds thickness to a mesh using a solidify modifier.
- **to_mesh(obj)**: An extra helper method to apply all modifiers on the object and convert it to mesh if not done so already. Returns the object reference. 
