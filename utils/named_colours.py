from matplotlib.colors import XKCD_COLORS, hex2color
from typing import Dict, Tuple, List
from matplotlib.patches import Patch


MANUAL_LIST_ = [
    "xkcd:blue",
    "xkcd:green",
    "xkcd:red",
    "xkcd:purple",
    "xkcd:yellow",
    "xkcd:pink",
    "xkcd:brown",
    "xkcd:orange",
    "xkcd:grey",
    "xkcd:cyan",
    "xkcd:magenta",
    "xkcd:lime",
    "xkcd:teal",
    "xkcd:navy blue",
    "xkcd:coral",
    "xkcd:golden",
    "xkcd:lavender",
    "xkcd:olive",
    "xkcd:peach",
    "xkcd:indigo",
]

def get_named_colours(n: int) -> List[Tuple[str, Tuple[float, float, float]]]:
    """
    Get a list of named colours from the manual list and the XKCD colour dictionary.
    
    Parameters:
    n (int): The number of colours to retrieve.
    
    Returns:
    List[Tuple[str, Tuple[float, float, float]]]: A list of tuples containing the colour name and its RGB values.
    """
    named_colours = []
    
    # Use colours from the manual list first
    if n <= len(MANUAL_LIST_):
        named_colours = MANUAL_LIST_[:n]
    else:
        # Use all manual colours and fetch the remaining from XKCD_COLORS, avoiding duplicates
        named_colours = MANUAL_LIST_
        remaining = n - len(MANUAL_LIST_)
        xkcd_colours = [(name, color) for name, color in XKCD_COLORS.items() if name not in MANUAL_LIST_]
        if remaining > len(xkcd_colours):
            raise ValueError(f"Requested {n} colours, but only {len(MANUAL_LIST_) + len(xkcd_colours)} are available.")
        named_colours.extend([name for name, _ in xkcd_colours[:remaining]])
    
    keep_only_name = lambda name: name.split("xkcd:")[-1].strip()
    
    return [(keep_only_name(name), hex2color(XKCD_COLORS[name])) for name in named_colours]

def visualize_colours(colours: List[Tuple[str, Tuple[float, float, float]]]) -> None:
    """
    Visualize the named colours using matplotlib with a legend.
    
    Parameters:
    colours (List[Tuple[str, Tuple[float, float, float]]]): A list of tuples containing the colour name and its RGB values.
    """
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4))
    for i, (_, rgb) in enumerate(colours):
        ax.add_patch(plt.Rectangle((i, 0), 1, 1, color=rgb))
    
    # Create legend
    legend_elements = [Patch(facecolor=rgb, edgecolor='none', label=name) for name, rgb in colours]
    ax.legend(handles=legend_elements, loc='upper center', bbox_to_anchor=(0.5, 1.1), ncol=4, fontsize=10)
    
    ax.set_xlim(0, len(colours))
    ax.set_ylim(0, 1)
    ax.axis('off')
    plt.show()

if __name__ == '__main__':
    colours = get_named_colours(30)
    print(colours)
    visualize_colours(colours)

