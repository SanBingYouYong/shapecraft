# bbox
def mug_body():
    return cube_bounding_box(name="mug_body", position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1.5))

def handle():
    return cube_bounding_box(name="handle", position=(0.75, 0, 0.75), rotation=(0, 0, 0), scale=(0.25, 0.5, 0.75))

# handle
def main():
    points = [(0, 0, 0), (0.1, 0, 0.3), (0.1, 0, 0.6), (0, 0, 0.9)]
    handle = Shapes.polyline(name="handle", points=points, bevel_depth=0.1, extrude=0.1, to_mesh=True)
    return handle

# mug_body
def main():
    return Shapes.cylinder(name="mug_body", position=(0, 0, 0), rotation=(0, 0, 0), scale=(1, 1, 1.5), vertices=64, depth=3)