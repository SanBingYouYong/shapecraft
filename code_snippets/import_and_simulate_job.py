import bpy
import sys
import json
from mathutils import Vector

def main():
    # Handle command-line arguments
    if '--' in sys.argv:
        args = sys.argv[sys.argv.index('--') + 1:]
    else:
        print("Usage: blender --background --python script.py -- <obj_path> <output_json_path>")
        return

    if len(args) != 2:
        print("Error: Two arguments are required")
        return

    obj_path, json_path = args[0], args[1]

    # Clear the scene
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()

    # Import the OBJ file
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.wm.obj_import(filepath=obj_path)
    imported_objects = bpy.context.selected_objects[:]

    # Join the objects into one
    bpy.context.view_layer.objects.active = imported_objects[0]
    bpy.ops.object.select_all(action='DESELECT')
    for obj in imported_objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = imported_objects[0]
    bpy.ops.object.join()

    # Apply transformations to ensure correct bounding box calculations
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Add rigid body properties to the joined object
    joined_object = bpy.context.view_layer.objects.active
    if joined_object.rigid_body is None:
        bpy.ops.rigidbody.object_add()
    joined_object.rigid_body.type = 'ACTIVE'
    joined_object.rigid_body.collision_shape = 'CONVEX_HULL'

    # Calculate the lowest point and create a ground plane
    def get_min_z(obj):
        min_z = float('inf')
        matrix = obj.matrix_world
        for v in obj.data.vertices:
            global_z = (matrix @ v.co).z
            min_z = min(min_z, global_z)
        return min_z if min_z != float('inf') else 0.0

    min_z = get_min_z(joined_object)
    bpy.ops.mesh.primitive_plane_add(size=50, location=(0, 0, min_z))
    ground = bpy.context.active_object
    if ground.rigid_body is None:
        bpy.ops.rigidbody.object_add()
    ground.rigid_body.type = 'PASSIVE'

    # Record the initial position
    initial_position = joined_object.location.copy()

    # Physics simulation settings
    scene = bpy.context.scene
    original_frame = scene.frame_current
    max_time = 10  # Maximum simulation time (seconds)
    max_frames = int(max_time * scene.render.fps)  # e.g., max frame is 240
    speed_threshold = 1e-5  # Stopping speed threshold

    # Run the physics simulation and record the maximum speed
    stopped_frame = max_frames
    max_speed = 0.0
    skip_frames = 5  # Skip the first few frames to avoid premature stopping
    previous_position = initial_position.copy()

    for frame in range(1, max_frames + 1):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        
        # Skip the first few frames
        if frame <= skip_frames:
            previous_position = joined_object.matrix_world.translation.copy()
            continue

        # Calculate the object's speed
        current_position = joined_object.matrix_world.translation
        velocity = current_position - previous_position
        speed = velocity.length
        max_speed = max(max_speed, speed)
        previous_position = current_position.copy()
        
        # Check if the object's speed is below the threshold
        if speed <= speed_threshold:
            stopped_frame = frame
            break

    # Calculate position change and record maximum speed and stopped frame
    delta = (joined_object.matrix_world.translation - initial_position).length
    position_change = {
        "obj": obj_path,
        "position_change": delta,
        "max_speed": max_speed,
        "stopped_frame": stopped_frame
    }

    # Export to JSON
    with open(json_path, 'w') as f:
        json.dump(position_change, f, indent=4)

if __name__ == "__main__":
    main()