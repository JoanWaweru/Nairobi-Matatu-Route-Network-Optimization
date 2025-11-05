import osmnx as ox
import pandas as pd

# Load the network
G = ox.load_graphml('nairobi_network.graphml')

# Define major matatu hubs/stages in Nairobi
# These are approximate coordinates - you can refine them
matatu_hubs = {
    'CBD': (-1.2864, 36.8172),  # City Centre
    'Westlands': (-1.2676, 36.8078),
    'Ngong Road': (-1.3028, 36.7817),
    'Thika Road Mall': (-1.2310, 36.8910),
    'Rongai': (-1.3970, 36.7360),
    'Kitengela': (-1.4520, 36.9530),
    'Ruiru': (-1.1460, 36.9610),
    'Kayole': (-1.2730, 36.9050),
    'Eastleigh': (-1.2800, 36.8470),
    'Kibera': (-1.3133, 36.7867),
    'Karen': (-1.3197, 36.7081),
    'Kasarani': (-1.2211, 36.8981),
    'Embakasi': (-1.3192, 36.8988),
    'Dandora': (-1.2547, 36.8978),
    'Buruburu': (-1.2833, 36.8778)
}

# Find nearest nodes in the graph for each hub
hub_nodes = {}
for name, (lat, lon) in matatu_hubs.items():
    nearest_node = ox.nearest_nodes(G, lon, lat)
    hub_nodes[name] = nearest_node
    print(f"{name}: Node {nearest_node}")

# Save hub information
hub_df = pd.DataFrame([
    {'name': name, 'node_id': node_id, 
     'lat': matatu_hubs[name][0], 'lon': matatu_hubs[name][1]}
    for name, node_id in hub_nodes.items()
])

hub_df.to_csv('matatu_hubs.csv', index=False)
print("\nHub data saved to 'matatu_hubs.csv'")