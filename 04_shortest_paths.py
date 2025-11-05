import osmnx as ox
import networkx as nx
import pandas as pd
import matplotlib.pyplot as plt

def safe_float(value, default=0.0):
    """Safely convert a value to float, handling strings and None"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

# Load network and hubs
print("Loading network...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
hubs = pd.read_csv('matatu_hubs.csv')

print(f"Network loaded: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")
print(f"Network type: {type(G).__name__}")

# Convert to undirected graph
print("\nConverting to undirected graph...")
G_undirected = ox.convert.to_undirected(G)
print(f"Converted: {G_undirected.number_of_nodes():,} nodes, {G_undirected.number_of_edges():,} edges")
print(f"Is MultiGraph: {G_undirected.is_multigraph()}")

# CRITICAL FIX: Convert all string weights to floats in the MultiGraph
print("\nConverting string weights to floats...")
edges_fixed = 0

for u, v, key, data in G_undirected.edges(data=True, keys=True):
    # Convert length_km from string to float
    if 'length_km' in data:
        data['length_km'] = safe_float(data['length_km'], 0.0)
    
    # Convert travel_time_min from string to float
    if 'travel_time_min' in data:
        data['travel_time_min'] = safe_float(data['travel_time_min'], 0.0)
    
    # Ensure length is float
    if 'length' in data:
        data['length'] = safe_float(data['length'], 0.0)
    
    # Ensure travel_time is float
    if 'travel_time' in data:
        data['travel_time'] = safe_float(data['travel_time'], 0.0)
    
    edges_fixed += 1
    
    if edges_fixed % 5000 == 0:
        print(f"  Fixed {edges_fixed:,} edges...", end='\r')

print(f"\n  ✓ Fixed {edges_fixed:,} edges")

# Verify the fix
print("\nVerifying edge weights after conversion...")
sample_edge = list(G_undirected.edges(data=True, keys=True))[0]
u, v, key, data = sample_edge
print(f"Sample edge: {u} → {v} (key: {key})")
print(f"  length_km: {data.get('length_km')} (type: {type(data.get('length_km')).__name__})")
print(f"  travel_time_min: {data.get('travel_time_min')} (type: {type(data.get('travel_time_min')).__name__})")

# Create a mapping of hub names to node IDs
hub_dict = dict(zip(hubs['name'], hubs['node_id']))

# Convert node IDs to integers if needed
for name in hub_dict:
    try:
        hub_dict[name] = int(hub_dict[name])
    except:
        pass

# Calculate shortest paths between key hub pairs
route_pairs = [
    ('CBD', 'Rongai'),
    ('CBD', 'Thika Road Mall'),
    ('CBD', 'Kitengela'),
    ('Westlands', 'Eastleigh'),
    ('CBD', 'Karen'),
    ('CBD', 'Ruiru'),
    ('Kibera', 'Eastleigh')
]

print("\n" + "=" * 60)
print("SHORTEST PATH ANALYSIS")
print("=" * 60)

results = []

for origin, destination in route_pairs:
    origin_node = hub_dict[origin]
    dest_node = hub_dict[destination]
    
    print(f"\n{origin} → {destination}")
    
    # Verify nodes exist
    if origin_node not in G_undirected.nodes():
        print(f"  ✗ Origin node not in graph!")
        continue
    if dest_node not in G_undirected.nodes():
        print(f"  ✗ Destination node not in graph!")
        continue
    
    try:
        # Calculate shortest path
        path = nx.shortest_path(
            G_undirected, 
            origin_node, 
            dest_node, 
            weight='travel_time_min'
        )
        
        # Calculate totals
        total_time = 0.0
        total_distance = 0.0
        
        # THIS IS THE CRITICAL FIX FOR MULTIGRAPH:
        for i in range(len(path) - 1):
            node_u = path[i]
            node_v = path[i + 1]
            
            if G_undirected.has_edge(node_u, node_v):
                # For MultiGraph, G[u][v] returns a dict of edges with keys
                edge_dict = G_undirected[node_u][node_v]
                
                # Get the first edge (key 0) - this is the one used by shortest_path
                # In an undirected graph from directed, there's typically only one edge
                edge_key = list(edge_dict.keys())[0]
                edge_data = edge_dict[edge_key]
                
                # Now we can safely get the attributes (already converted to float)
                time_min = edge_data.get('travel_time_min', 0.0)
                dist_km = edge_data.get('length_km', 0.0)
                
                total_time += time_min
                total_distance += dist_km
        
        avg_speed = (total_distance / (total_time / 60)) if total_time > 0 else 0
        
        results.append({
            'Origin': origin,
            'Destination': destination,
            'Travel Time (min)': round(total_time, 2),
            'Distance (km)': round(total_distance, 2),
            'Num Segments': len(path) - 1,
            'Avg Speed (km/h)': round(avg_speed, 2)
        })
        
        print(f"  ✓ Travel Time: {total_time:.2f} minutes")
        print(f"  ✓ Distance: {total_distance:.2f} km")
        print(f"  ✓ Route segments: {len(path) - 1}")
        print(f"  ✓ Average speed: {avg_speed:.2f} km/h")
        
    except nx.NetworkXNoPath:
        print(f"  ✗ NO PATH FOUND")
        results.append({
            'Origin': origin,
            'Destination': destination,
            'Travel Time (min)': None,
            'Distance (km)': None,
            'Num Segments': None,
            'Avg Speed (km/h)': None
        })
    except Exception as e:
        print(f"  ✗ ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        results.append({
            'Origin': origin,
            'Destination': destination,
            'Travel Time (min)': None,
            'Distance (km)': None,
            'Num Segments': None,
            'Avg Speed (km/h)': None
        })

# Save results
results_df = pd.DataFrame(results)
results_df.to_csv('shortest_paths_analysis.csv', index=False)

print("\n" + "=" * 60)
print("SUMMARY STATISTICS")
print("=" * 60)

# Filter out None values
valid_results = results_df.dropna()

if not valid_results.empty:
    print(f"\n✓ Routes successfully calculated: {len(valid_results)}/{len(results_df)}")
    print(f"\nAverage travel time: {valid_results['Travel Time (min)'].mean():.2f} minutes")
    print(f"Average distance: {valid_results['Distance (km)'].mean():.2f} km")
    print(f"Average speed: {valid_results['Avg Speed (km/h)'].mean():.2f} km/h")
    
    print(f"\nLongest route:")
    longest_idx = valid_results['Distance (km)'].idxmax()
    longest = valid_results.loc[longest_idx]
    print(f"  {longest['Origin']} → {longest['Destination']}")
    print(f"  Distance: {longest['Distance (km)']:.2f} km")
    print(f"  Time: {longest['Travel Time (min)']:.2f} minutes")
    
    print(f"\nShortest route:")
    shortest_idx = valid_results['Distance (km)'].idxmin()
    shortest = valid_results.loc[shortest_idx]
    print(f"  {shortest['Origin']} → {shortest['Destination']}")
    print(f"  Distance: {shortest['Distance (km)']:.2f} km")
    print(f"  Time: {shortest['Travel Time (min)']:.2f} minutes")
    
    # Create visualization
    print("\nCreating visualization...")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    
    # Create route labels
    valid_results['Route'] = valid_results['Origin'] + ' → ' + valid_results['Destination']
    
    # Plot 1: Travel times
    ax1.bar(range(len(valid_results)), valid_results['Travel Time (min)'], color='steelblue')
    ax1.set_xticks(range(len(valid_results)))
    ax1.set_xticklabels(valid_results['Route'], rotation=45, ha='right')
    ax1.set_title('Travel Times Between Major Hubs', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Travel Time (minutes)', fontsize=10)
    ax1.grid(axis='y', alpha=0.3)
    
    # Plot 2: Distances
    ax2.bar(range(len(valid_results)), valid_results['Distance (km)'], color='coral')
    ax2.set_xticks(range(len(valid_results)))
    ax2.set_xticklabels(valid_results['Route'], rotation=45, ha='right')
    ax2.set_title('Distances Between Major Hubs', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Distance (km)', fontsize=10)
    ax2.grid(axis='y', alpha=0.3)
    
    plt.tight_layout()
    plt.savefig('shortest_paths_visualization.png', dpi=300, bbox_inches='tight')
    print("✓ Visualization saved to 'shortest_paths_visualization.png'")
    
else:
    print("\n⚠️ WARNING: No valid routes calculated!")

print("\n✓ Results saved to 'shortest_paths_analysis.csv'")
print("=" * 60)