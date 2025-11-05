import osmnx as ox
import networkx as nx

# Define Nairobi bounding box
# These coordinates cover central Nairobi and major suburbs
place_name = "Nairobi, Kenya"

# Download the street network
print("Downloading Nairobi street network...")
G = ox.graph_from_place(place_name, network_type='drive')

# Save the graph for later use
ox.save_graphml(G, filepath='nairobi_network.graphml')

print(f"Network downloaded successfully!")
print(f"Nodes: {G.number_of_nodes()}")
print(f"Edges: {G.number_of_edges()}")

# Quick visualization
fig, ax = ox.plot_graph(G, node_size=0, edge_linewidth=0.5)
plt.savefig('nairobi_network.png', dpi=300, bbox_inches='tight')