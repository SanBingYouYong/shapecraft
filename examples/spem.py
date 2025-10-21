import bpy
import math
from mathutils import Vector

"""
PEM: Selected Primitives, Extra(curve+text), Modifiers
"""


class Shapes:
    @staticmethod
    def cube(name, position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1)):
        """
        Create a cube in Blender.

        Args:
            name (str): Name of the cube object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors

        Returns:
            bpy.types.Object: The created cube object
        """
        # Create cube
        bpy.ops.mesh.primitive_cube_add(size=1, location=position)
        cube = bpy.context.active_object

        # Set name
        cube.name = name

        # Apply rotation and scale
        cube.rotation_euler = rotation
        cube.scale = scale

        return cube

    @staticmethod
    def sphere(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        segments=32,
        rings=16,
    ):
        """
        Create a UV sphere in Blender.

        Args:
            name (str): Name of the sphere object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            segments (int): Number of segments (longitudinal)
            rings (int): Number of rings (latitudinal)

        Returns:
            bpy.types.Object: The created sphere object
        """
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=segments, ring_count=rings, radius=1, location=position
        )
        sphere = bpy.context.active_object

        # Set name
        sphere.name = name

        # Apply rotation and scale
        sphere.rotation_euler = rotation
        sphere.scale = scale

        return sphere

    @staticmethod
    def cylinder(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        vertices=32,
        depth=2,
    ):
        """
        Create a cylinder in Blender.

        Args:
            name (str): Name of the cylinder object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            vertices (int): Number of vertices in the circular base
            depth (float): Height of the cylinder

        Returns:
            bpy.types.Object: The created cylinder object
        """
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=vertices, radius=1, depth=depth, location=position
        )
        cylinder = bpy.context.active_object

        # Set name
        cylinder.name = name

        # Apply rotation and scale
        cylinder.rotation_euler = rotation
        cylinder.scale = scale

        return cylinder

    @staticmethod
    def cone(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        vertices=32,
        radius=1,
        depth=2,
    ):
        """
        Create a cone in Blender.

        Args:
            name (str): Name of the cone object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            vertices (int): Number of vertices in the circular base
            radius (float): Radius of the base
            depth (float): Height of the cone

        Returns:
            bpy.types.Object: The created cone object
        """
        bpy.ops.mesh.primitive_cone_add(
            vertices=vertices, radius1=radius, radius2=0, depth=depth, location=position
        )
        cone = bpy.context.active_object

        # Set name
        cone.name = name

        # Apply rotation and scale
        cone.rotation_euler = rotation
        cone.scale = scale

        return cone

    @staticmethod
    def plane(name, position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1), size=2):
        """
        Create a plane in Blender.

        Args:
            name (str): Name of the plane object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            size (float): Size of the plane

        Returns:
            bpy.types.Object: The created plane object
        """
        bpy.ops.mesh.primitive_plane_add(size=size, location=position)
        plane = bpy.context.active_object

        # Set name
        plane.name = name

        # Apply rotation and scale
        plane.rotation_euler = rotation
        plane.scale = scale

        return plane

    @staticmethod
    def bezier_curve(
        name, points, bevel_depth=0.0, extrude=0.0, fill_caps=False, to_mesh=True
    ):
        """
        Create a bezier curve in Blender with options for both flat curves with no volume
        and volumetric curves with bevel/extrude.

        Parameters:
        - name (str): Name of the curve object
        - points (list): List of points [(x1, y1, z1), (x2, y2, z2), ...]
        - bevel_depth (float): Depth of the bevel
        - extrude (float): Extrusion amount
        - fill_caps (bool): Whether to fill the caps of the beveled curve
        - to_mesh (bool): Whether to convert the curve to a mesh after creation

        Returns:
        - The created curve object
        """
        # Create curve data block
        curve_data = bpy.data.curves.new(name=name, type="CURVE")
        curve_data.dimensions = "3D"

        curve_data.fill_mode = "FULL"
        curve_data.bevel_depth = bevel_depth
        curve_data.extrude = extrude
        curve_data.use_fill_caps = fill_caps

        # Create a new spline in the curve
        spline = curve_data.splines.new("BEZIER")

        # Resize the spline to match the number of points
        if len(points) > 1:
            spline.bezier_points.add(len(points) - 1)

        # Set the points
        for i, point in enumerate(points):
            spline.bezier_points[i].co = Vector(point)
            spline.bezier_points[i].handle_left_type = "AUTO"
            spline.bezier_points[i].handle_right_type = "AUTO"

        # Create object with the curve data
        curve_obj = bpy.data.objects.new(name, curve_data)

        # Link the object to the scene
        bpy.context.collection.objects.link(curve_obj)

        # Set as active object
        bpy.context.view_layer.objects.active = curve_obj
        curve_obj.select_set(True)

        if to_mesh:
            bpy.ops.object.convert(target="MESH")
            return bpy.context.active_object
        else:
            return curve_obj

    @staticmethod
    def circle(
        name,
        location=(0, 0, 0),
        radius=1.0,
        segments=32,
        bevel_depth=0.0,
        extrude=0.0,
        to_mesh=True,
    ):
        """
        Create a circular curve in Blender.

        Parameters:
        - name (str): Name of the circle object
        - location (tuple): Center location (x, y, z)
        - radius (float): Radius of the circle
        - segments (int): Number of segments (resolution)
        - bevel_depth (float): Depth of the bevel
        - extrude (float): Extrusion amount
        - to_mesh (bool): Whether to convert the curve to a mesh after creation

        Returns:
        - The created circle object
        """

        # Create curve data block
        curve_data = bpy.data.curves.new(name=name, type="CURVE")
        curve_data.dimensions = "3D"
        curve_data.fill_mode = "FULL"

        # Set bevel and extrude properties
        curve_data.bevel_depth = bevel_depth
        curve_data.extrude = extrude

        # Create a new spline in the curve
        spline = curve_data.splines.new("NURBS")

        # Configure the spline to be circular
        spline.use_cyclic_u = True
        spline.resolution_u = 8
        spline.points.add(segments - 1)

        # Calculate points around the circle
        for i in range(segments):
            angle = 2.0 * math.pi * i / segments
            x = location[0] + radius * math.cos(angle)
            y = location[1] + radius * math.sin(angle)
            z = location[2]

            # NURBS points have 4D coordinates (x, y, z, w)
            spline.points[i].co = (x, y, z, 1.0)

        # Create object with the curve data
        circle_obj = bpy.data.objects.new(name, curve_data)

        # Link the object to the scene
        bpy.context.collection.objects.link(circle_obj)

        # Set as active object
        bpy.context.view_layer.objects.active = circle_obj
        circle_obj.select_set(True)

        if to_mesh:
            bpy.ops.object.convert(target="MESH")
            return bpy.context.active_object
        else:
            return circle_obj

    @staticmethod
    def polyline(
        name,
        points,
        closed=False,
        bevel_depth=0.0,
        extrude=0.0,
        fill_caps=False,
        to_mesh=True,
    ):
        """
        Create a flat polyline (connected straight line segments) in Blender with optional bevel and extrude.

        Parameters:
        - name (str): Name of the curve object
        - points (list): List of points [(x1, y1, z1), (x2, y2, z2), ...]
        - closed (bool): Whether to close the curve (connect last point to first)
        - bevel_depth (float): Depth of the bevel
        - extrude (float): Extrusion amount
        - use_fill_caps (bool): Whether to fill caps when beveling
        - to_mesh (bool): Whether to convert the curve to a mesh after creation

        Returns:
        - The created curve object
        """
        # Create curve data block
        curve_data = bpy.data.curves.new(name=name, type="CURVE")
        curve_data.dimensions = "3D"

        # Set bevel, extrude, and fill caps properties
        curve_data.bevel_depth = bevel_depth
        curve_data.extrude = extrude
        curve_data.use_fill_caps = fill_caps

        # Create a new spline in the curve
        spline = curve_data.splines.new("POLY")

        # Set cyclic property (closed curve)
        spline.use_cyclic_u = closed

        # Resize the spline to match the number of points
        if len(points) > 1:
            spline.points.add(len(points) - 1)

        # Set the points
        for i, point in enumerate(points):
            # Polyline points have 4D coordinates (x, y, z, w)
            spline.points[i].co = (*point, 1.0)

        # Create object with the curve data
        curve_obj = bpy.data.objects.new(name, curve_data)

        # Link the object to the scene
        bpy.context.collection.objects.link(curve_obj)

        # Set as active object
        bpy.context.view_layer.objects.active = curve_obj
        curve_obj.select_set(True)

        if to_mesh:
            bpy.ops.object.convert(target="MESH")
            return bpy.context.active_object
        else:
            return curve_obj

    @staticmethod
    def text(
        name,
        text="Text",
        location=(0, 0, 0),
        size=1.0,
        extrude=0.0,
        align="CENTER",
        bevel_depth=0.0,
        to_mesh=True,
    ):
        """
        Create a text object in Blender.

        Parameters:
        - name (str): Name of the text object
        - text (str): The text content
        - location (tuple): Location (x, y, z)
        - size (float): Text size
        - extrude (float): Extrusion depth
        - align (str): Text alignment ('LEFT', 'CENTER', 'RIGHT')
        - bevel_depth (float): Bevel depth for the text
        - to_mesh (bool): Whether to convert the curve to a mesh after creation

        Returns:
        - The created text object
        """
        # Create text data block
        text_data = bpy.data.curves.new(name=name, type="FONT")

        # Set text content and properties
        text_data.body = text
        text_data.size = size
        text_data.extrude = extrude
        text_data.align_x = align
        text_data.bevel_depth = bevel_depth  # Set bevel depth

        # Create object with the text data
        text_obj = bpy.data.objects.new(name, text_data)

        # Set location
        text_obj.location = location

        # Link the object to the scene
        bpy.context.collection.objects.link(text_obj)

        # Set as active object
        bpy.context.view_layer.objects.active = text_obj
        text_obj.select_set(True)

        if to_mesh:
            bpy.ops.object.convert(target="MESH")
            return bpy.context.active_object
        else:
            return text_obj

    @staticmethod
    def pyramid(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        base_size=2,
        height=2,
    ):
        """
        Create a pyramid in Blender.

        Args:
            name (str): Name of the pyramid object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            base_size (float): Size of the square base
            height (float): Height of the pyramid

        Returns:
            bpy.types.Object: The created pyramid object
        """
        # Create a new mesh and object
        mesh = bpy.data.meshes.new(name + "Mesh")
        pyramid = bpy.data.objects.new(name, mesh)

        # Define vertices and faces
        half_size = base_size / 2
        vertices = [
            Vector((-half_size, -half_size, 0)),  # 0: bottom left
            Vector((half_size, -half_size, 0)),  # 1: bottom right
            Vector((half_size, half_size, 0)),  # 2: top right
            Vector((-half_size, half_size, 0)),  # 3: top left
            Vector((0, 0, height)),  # 4: apex
        ]

        faces = [
            [0, 1, 2, 3],  # base
            [0, 1, 4],  # front face
            [1, 2, 4],  # right face
            [2, 3, 4],  # back face
            [3, 0, 4],  # left face
        ]

        # Create the mesh
        mesh.from_pydata(vertices, [], faces)
        mesh.update()

        # Link object to scene
        bpy.context.collection.objects.link(pyramid)

        # Set location, rotation, and scale
        pyramid.location = position
        pyramid.rotation_euler = rotation
        pyramid.scale = scale

        return pyramid

    @staticmethod
    def capsule(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        radius=1,
        height=2,
        segments=32,
    ):
        """
        Create a capsule in Blender.

        Args:
            name (str): Name of the capsule object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            radius (float): Radius of the capsule
            height (float): Height of the capsule (excluding hemispheres)
            segments (int): Resolution of the circular cross-section

        Returns:
            bpy.types.Object: The created capsule object
        """
        # Create a UV sphere for the top hemisphere
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=segments,
            ring_count=segments // 2,
            radius=radius,
            location=(position[0], position[1], position[2] + height / 2),
        )
        top_sphere = bpy.context.active_object

        # Create a UV sphere for the bottom hemisphere
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=segments,
            ring_count=segments // 2,
            radius=radius,
            location=(position[0], position[1], position[2] - height / 2),
        )
        bottom_sphere = bpy.context.active_object

        # Create a cylinder for the middle section
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=segments, radius=radius, depth=height, location=position
        )
        cylinder = bpy.context.active_object

        # Join all objects into one with union
        union_mod = cylinder.modifiers.new(name="Union", type="BOOLEAN")
        union_mod.operation = "UNION"
        union_mod.object = top_sphere
        bpy.context.view_layer.objects.active = cylinder
        bpy.ops.object.modifier_apply(modifier=union_mod.name)
        bpy.data.objects.remove(top_sphere, do_unlink=True)
        union_mod = cylinder.modifiers.new(name="Union", type="BOOLEAN")
        union_mod.operation = "UNION"
        union_mod.object = bottom_sphere
        bpy.context.view_layer.objects.active = cylinder
        bpy.ops.object.modifier_apply(modifier=union_mod.name)
        bpy.data.objects.remove(bottom_sphere, do_unlink=True)

        capsule = cylinder
        capsule.name = name

        # Apply rotation and scale
        capsule.rotation_euler = rotation
        capsule.scale = scale

        return capsule

    @staticmethod
    def prism(
        name,
        position=(0, 0, 0),
        rotation=(0, 0, 0),
        scale=(1, 1, 1),
        sides=3,
        radius=1,
        height=2,
    ):
        """
        Create a prism in Blender.

        Args:
            name (str): Name of the prism object
            position (tuple): (x, y, z) position coordinates
            rotation (tuple): (x, y, z) rotation in radians
            scale (tuple): (x, y, z) scale factors
            sides (int): Number of sides for the base (3 for triangular prism, etc.)
            radius (float): Radius of the base
            height (float): Height of the prism

        Returns:
            bpy.types.Object: The created prism object
        """
        # Create cylinder with specified number of sides
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=sides, radius=radius, depth=height, location=position
        )
        prism = bpy.context.active_object
        prism.name = name

        # Apply rotation and scale
        prism.rotation_euler = rotation
        prism.scale = scale

        return prism


class Modifiers:
    @staticmethod
    def boolean(obj_a, obj_b, operation="DIFFERENCE", remove=True, apply=True):
        """
        Applies a Boolean operation between two objects in Blender.

        Parameters:
        obj_a (bpy.types.Object): The main object to which the Boolean modifier is applied.
        obj_b (bpy.types.Object): The second object used as the Boolean operand.
        operation (str): The Boolean operation to apply ('INTERSECT', 'UNION', or 'DIFFERENCE').
        remove (bool): Whether to delete obj_b after applying the modifier.
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        if not obj_a or not obj_b:
            print("Error: One or both objects are missing.")
            return

        bool_mod = obj_a.modifiers.new(name="Boolean", type="BOOLEAN")
        bool_mod.object = obj_b
        bool_mod.operation = operation

        if apply:
            bpy.context.view_layer.objects.active = obj_a
            bpy.ops.object.modifier_apply(modifier=bool_mod.name)
            if remove:
                bpy.data.objects.remove(obj_b, do_unlink=True)
            obj_a.select_set(True)
            return obj_a

        if remove:
            bpy.data.objects.remove(obj_b, do_unlink=True)
        return bool_mod

    @staticmethod
    def subdivision(obj, levels=2, render_levels=3, apply=True):
        """
        Applies a subdivision surface modifier to smooth an object.

        Parameters:
        obj (bpy.types.Object): The object to modify.
        levels (int): The number of subdivisions in the viewport.
        render_levels (int): The number of subdivisions in the final render.
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Subdivision", type="SUBSURF")
        mod.levels = levels
        mod.render_levels = render_levels
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def bevel(obj, width=0.1, segments=3, affect="EDGES", apply=True):
        """
        Adds a bevel modifier to round the edges of an object.

        Parameters:
        obj (bpy.types.Object): The object to modify.
        width (float): The width of the bevel effect.
        segments (int): The number of segments used for smoothing.
        affect (str): The type of elements affected ('VERTICES' or 'EDGES').
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = width
        mod.segments = segments
        mod.affect = affect
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def array(obj, count=5, relative_offset=(1.2, 0, 0), apply=True):
        """
        Applies an array modifier to duplicate an object in a linear fashion.

        Parameters:
        obj (bpy.types.Object): The object to duplicate.
        count (int): The number of copies.
        relative_offset (tuple): The relative offset for each duplicate along (X, Y, Z).
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Array", type="ARRAY")
        mod.count = count
        mod.relative_offset_displace = relative_offset
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def mirror(obj, axis=(True, False, False), use_clip=True, apply=True):
        """
        Adds a mirror modifier to reflect an object across one or more axes.

        Parameters:
        obj (bpy.types.Object): The object to modify.
        axis (tuple): Boolean flags for mirroring along the X, Y, and Z axes.
        use_clip (bool): Whether to prevent vertices from moving past the mirror plane.
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Mirror", type="MIRROR")
        mod.use_axis = axis
        mod.use_clip = use_clip
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def curve(obj, curve_obj, deform_axis="POS_X", apply=True):
        """
        Bends an object along a curve using a curve modifier.

        Parameters:
        obj (bpy.types.Object): The object to deform.
        curve_obj (bpy.types.Object): The curve object used for deformation.
        deform_axis (str): The axis along which the deformation occurs ('POS_X', 'POS_Y', etc.).
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Curve", type="CURVE")
        mod.object = curve_obj
        mod.deform_axis = deform_axis
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def solidify(obj, thickness=0.2, apply=True):
        """
        Adds thickness to a mesh using a solidify modifier.

        Parameters:
        obj (bpy.types.Object): The object to modify.
        thickness (float): The thickness of the extrusion.
        apply (bool): Whether to apply the modifier immediately.

        Returns:
        bpy.types.Object or bpy.types.Modifier: The object with the applied modifier if apply=True,
                                                otherwise the modifier instance.
        """
        mod = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
        mod.thickness = thickness
        if apply:
            bpy.context.view_layer.objects.active = obj
            bpy.ops.object.modifier_apply(modifier=mod.name)
            obj.select_set(True)
            return obj
        return mod

    @staticmethod
    def to_mesh(obj):
        """
        Apply all modifiers on an object and convert it to a mesh.

        Parameters:
        obj (bpy.types.Object): The object to process.

        Returns:
        bpy.types.Object: The object converted to a mesh.
        """
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.convert(target="MESH")
        return obj
