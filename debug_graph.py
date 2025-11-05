import osmnx as ox
import networkx as nx

print("DETAILED GRAPH DEBUGGING")
print("=" * 60)

# Load the graph
print("\n1. Loading graph...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
print(f"   Loaded: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")
print(f"   Type: {type(G).__name__}")

# Convert to undirected
print("\n2. Converting to undirected...")
G_undirected = ox.convert.to_undirected(G)
print(f"   After conversion: {G_undirected.number_of_nodes():,} nodes, {G_undirected.number_of_edges():,} edges")
print(f"   Type: {type(G_undirected).__name__}")

# Inspect first 10 edges in detail
print("\n3. Inspecting first 10 edges in UNDIRECTED graph:")
print("-" * 60)

edge_count = 0
for u, v, data in G_undirected.edges(data=True):
    if edge_count >= 10:
        break
    
    print(f"\nEdge #{edge_count + 1}: {u} → {v}")
    print(f"  Type of data: {type(data)}")
    print(f"  Data keys: {list(data.keys())[:10]}")  # First 10 keys
    
    # Check specific attributes
    for attr in ['length', 'length_km', 'travel_time', 'travel_time_min', 'speed_kph']:
        if attr in data:
            value = data[attr]
            print(f"  {attr}: {value} (type: {type(value).__name__})")
        else:
            print(f"  {attr}: NOT FOUND")
    
    edge_count += 1

# Test accessing edge data the way the script does
print("\n4. Testing edge access method used in shortest_paths script:")
print("-" * 60)

# Get first edge
edges = list(G_undirected.edges())
if edges:
    u, v = edges[0]
    print(f"Testing edge: {u} → {v}")
    
    # Check if edge exists
    print(f"Has edge: {G_undirected.has_edge(u, v)}")
    
    # Try to access edge data
    edge_data = G_undirected[u][v]
    print(f"Edge data type: {type(edge_data)}")
    print(f"Edge data: {edge_data}")
    
    # Try to get attributes
    if isinstance(edge_data, dict):
        print("\nEdge data is a dict")
        print(f"Keys: {list(edge_data.keys())}")
        
        # Check for travel_time_min
        travel_time = edge_data.get('travel_time_min', 'NOT FOUND')
        length_km = edge_data.get('length_km', 'NOT FOUND')
        print(f"travel_time_min: {travel_time}")
        print(f"length_km: {length_km}")

# Check if it's actually a simple graph or multigraph
print("\n5. Graph structure analysis:")
print("-" * 60)
print(f"Is multigraph: {G_undirected.is_multigraph()}")
print(f"Is directed: {G_undirected.is_directed()}")

# If it's a Graph (not MultiGraph), the edge access is different
if not G_undirected.is_multigraph():
    print("\nThis is a SIMPLE GRAPH (not MultiGraph)")
    print("Edge access: G[u][v] returns edge attributes directly")
else:
    print("\nThis is a MULTIGRAPH")
    print("Edge access: G[u][v] returns a dict of edges (with keys)")

# Test with a sample path
print("\n6. Simulating path weight calculation:")
print("-" * 60)

# Get a simple path (first 5 nodes)
nodes = list(G_undirected.nodes())[:5]
print(f"Test path nodes: {nodes}")

total = 0
for i in range(len(nodes) - 1):
    u, v = nodes[i], nodes[i+1]
    
    if G_undirected.has_edge(u, v):
        print(f"\nEdge {u} → {v}:")
        edge_data = G_undirected[u][v]
        print(f"  Edge data type: {type(edge_data)}")
        
        # Try different access methods
        if isinstance(edge_data, dict):
            # Could be simple graph edge attrs or multigraph dict
            if 'travel_time_min' in edge_data:
                weight = edge_data['travel_time_min']
                print(f"  Direct access: travel_time_min = {weight}")
            elif 0 in edge_data:
                # MultiGraph with key 0
                if 'travel_time_min' in edge_data[0]:
                    weight = edge_data[0]['travel_time_min']
                    print(f"  MultiGraph access: travel_time_min = {weight}")
            else:
                print(f"  Available keys: {list(edge_data.keys())[:5]}")
                weight = 0
        else:
            print(f"  Unexpected data type!")
            weight = 0
        
        total += weight
    else:
        print(f"\nEdge {u} → {v}: NOT CONNECTED")

print(f"\nTotal weight for test path: {total}")

print("\n" + "=" * 60)
print("Debugging complete!")
print("\nNext steps based on findings above:")
print("1. Check if edge attributes exist after conversion")
print("2. Verify the correct way to access edge data")
print("3. Ensure weights are numeric, not strings")
print("=" * 60)