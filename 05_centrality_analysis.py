import osmnx as ox
import networkx as nx
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.cm as cm
from matplotlib.colors import Normalize

def safe_float(value, default=0.0):
    """Safely convert a value to float"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

# Load network
print("Loading network...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
print(f"Network loaded: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")

# Convert to undirected graph
print("Converting to undirected graph...")
G_undirected = ox.convert.to_undirected(G)
print(f"Converted: {G_undirected.number_of_nodes():,} nodes, {G_undirected.number_of_edges():,} edges")

# Convert string weights to floats (same as before)
print("\nConverting string weights to floats...")
edges_fixed = 0

for u, v, key, data in G_undirected.edges(data=True, keys=True):
    if 'length_km' in data:
        data['length_km'] = safe_float(data['length_km'], 0.0)
    if 'travel_time_min' in data:
        data['travel_time_min'] = safe_float(data['travel_time_min'], 0.0)
    if 'length' in data:
        data['length'] = safe_float(data['length'], 0.0)
    if 'travel_time' in data:
        data['travel_time'] = safe_float(data['travel_time'], 0.0)
    
    edges_fixed += 1
    if edges_fixed % 5000 == 0:
        print(f"  Fixed {edges_fixed:,} edges...", end='\r')

print(f"\n  ✓ Fixed {edges_fixed:,} edges")

print("\n" + "=" * 60)
print("BETWEENNESS CENTRALITY ANALYSIS")
print("=" * 60)

# For large networks, we'll use a sample for faster computation
# You can increase k for more accuracy (but slower computation)
# k=None computes exact centrality (can take hours for large networks)

print("\nComputing betweenness centrality...")
print("NOTE: Using k=2000 nodes for sampling (faster computation)")
print("For full analysis, set k=None (will take much longer)")
print()

# Compute betweenness centrality
# Using weight='travel_time_min' to find critical intersections based on travel time
betweenness = nx.betweenness_centrality(
    G_undirected,
    weight='travel_time_min',
    k=2000,  # Sample 2000 nodes for speed
    normalized=True
)

print("✓ Centrality computed successfully!")

# Sort nodes by centrality
sorted_nodes = sorted(betweenness.items(), key=lambda x: x[1], reverse=True)

# Get top 20 most critical intersections
top_critical = sorted_nodes[:20]

print("\n" + "=" * 60)
print("TOP 20 MOST CRITICAL INTERSECTIONS")
print("=" * 60)
print("(Nodes that lie on the most shortest paths)\n")

critical_data = []
for i, (node, centrality) in enumerate(top_critical, 1):
    node_data = G_undirected.nodes[node]
    lat = node_data.get('y', 'N/A')
    lon = node_data.get('x', 'N/A')
    
    # Try to get street name if available
    street_name = "Unknown"
    # Check edges connected to this node for street names
    edges = G_undirected.edges(node, data=True, keys=True)
    for u, v, key, data in edges:
        if 'name' in data and data['name']:
            street_name = data['name']
            break
    
    print(f"{i:2d}. Node {node}")
    print(f"    Centrality: {centrality:.6f}")
    print(f"    Location: ({lat:.4f}, {lon:.4f})")
    if street_name != "Unknown":
        print(f"    Near: {street_name}")
    print()
    
    critical_data.append({
        'Rank': i,
        'Node ID': node,
        'Betweenness Centrality': centrality,
        'Latitude': lat,
        'Longitude': lon,
        'Street': street_name
    })

# Save results
critical_df = pd.DataFrame(critical_data)
critical_df.to_csv('critical_intersections.csv', index=False)
print("✓ Results saved to 'critical_intersections.csv'")

# Centrality statistics
print("\n" + "=" * 60)
print("CENTRALITY STATISTICS")
print("=" * 60)

centrality_values = list(betweenness.values())
print(f"\nTotal nodes analyzed: {len(betweenness):,}")
print(f"Mean centrality: {np.mean(centrality_values):.6f}")
print(f"Median centrality: {np.median(centrality_values):.6f}")
print(f"Max centrality: {np.max(centrality_values):.6f}")
print(f"Min centrality: {np.min(centrality_values):.6f}")
print(f"Std deviation: {np.std(centrality_values):.6f}")

# Calculate percentage of nodes with high centrality
high_centrality_threshold = np.percentile(centrality_values, 95)
high_centrality_count = sum(1 for c in centrality_values if c >= high_centrality_threshold)
print(f"\nNodes in top 5% (centrality ≥ {high_centrality_threshold:.6f}): {high_centrality_count:,}")

# Visualization 1: Network with node colors based on centrality
print("\n" + "=" * 60)
print("CREATING VISUALIZATIONS")
print("=" * 60)

print("\n1. Creating network visualization with critical nodes highlighted...")

# Get node colors based on centrality
node_colors = [betweenness.get(node, 0) for node in G_undirected.nodes()]

# Create figure
fig, ax = ox.plot_graph(
    G_undirected,
    node_color=node_colors,
    node_size=15,
    node_zorder=2,
    edge_linewidth=0.3,
    edge_color='#999999',
    bgcolor='white',
    show=False,
    close=False,
    figsize=(12, 12)
)

# Add colorbar
sm = cm.ScalarMappable(
    cmap=plt.cm.Reds,
    norm=Normalize(vmin=0, vmax=max(node_colors))
)
sm.set_array([])
cbar = plt.colorbar(sm, ax=ax, fraction=0.03, pad=0.04)
cbar.set_label('Betweenness Centrality', rotation=270, labelpad=20, fontsize=10)

plt.title('Nairobi Road Network - Critical Intersections\n(Darker Red = More Critical)', 
          fontsize=14, fontweight='bold', pad=20)
plt.tight_layout()
plt.savefig('centrality_network_map.png', dpi=300, bbox_inches='tight')
print("   ✓ Saved: 'centrality_network_map.png'")

# Visualization 2: Histogram of centrality distribution
print("\n2. Creating centrality distribution histogram...")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Histogram of all centrality values
ax1.hist(centrality_values, bins=50, color='steelblue', edgecolor='black', alpha=0.7)
ax1.set_xlabel('Betweenness Centrality', fontsize=11)
ax1.set_ylabel('Number of Nodes', fontsize=11)
ax1.set_title('Distribution of Betweenness Centrality\n(All Nodes)', fontsize=12, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)

# Log scale for better visualization
ax1.set_yscale('log')

# Bar chart of top 20 critical nodes
top_20_df = critical_df.head(20)
ax2.barh(range(len(top_20_df)), top_20_df['Betweenness Centrality'], color='coral')
ax2.set_yticks(range(len(top_20_df)))
ax2.set_yticklabels([f"#{row['Rank']}" for _, row in top_20_df.iterrows()], fontsize=9)
ax2.set_xlabel('Betweenness Centrality', fontsize=11)
ax2.set_ylabel('Node Rank', fontsize=11)
ax2.set_title('Top 20 Most Critical Intersections', fontsize=12, fontweight='bold')
ax2.grid(axis='x', alpha=0.3)
ax2.invert_yaxis()

plt.tight_layout()
plt.savefig('centrality_distribution.png', dpi=300, bbox_inches='tight')
print("   ✓ Saved: 'centrality_distribution.png'")

# Visualization 3: Geographic plot of top critical nodes
print("\n3. Creating geographic plot of critical intersections...")

fig, ax = plt.subplots(figsize=(12, 10))

# Plot all edges in light gray
for u, v, key, data in list(G_undirected.edges(data=True, keys=True))[:5000]:  # Sample for speed
    if 'geometry' in data:
        xs, ys = data['geometry'].xy
        ax.plot(xs, ys, color='lightgray', linewidth=0.5, alpha=0.5, zorder=1)

# Plot top critical nodes
top_nodes = critical_df.head(20)
scatter = ax.scatter(
    top_nodes['Longitude'],
    top_nodes['Latitude'],
    c=top_nodes['Betweenness Centrality'],
    s=top_nodes['Betweenness Centrality'] * 5000,  # Size proportional to centrality
    cmap='Reds',
    alpha=0.7,
    edgecolors='black',
    linewidth=1.5,
    zorder=3
)

# Add labels for top 5
for _, row in top_nodes.head(5).iterrows():
    ax.annotate(
        f"#{int(row['Rank'])}",
        xy=(row['Longitude'], row['Latitude']),
        xytext=(5, 5),
        textcoords='offset points',
        fontsize=9,
        fontweight='bold',
        bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7)
    )

# Colorbar
cbar = plt.colorbar(scatter, ax=ax, fraction=0.046, pad=0.04)
cbar.set_label('Betweenness Centrality', rotation=270, labelpad=20)

ax.set_xlabel('Longitude', fontsize=11)
ax.set_ylabel('Latitude', fontsize=11)
ax.set_title('Geographic Distribution of Critical Intersections\n(Top 20 - Size indicates importance)', 
             fontsize=13, fontweight='bold')
ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('critical_nodes_geographic.png', dpi=300, bbox_inches='tight')
print("   ✓ Saved: 'critical_nodes_geographic.png'")

# Summary interpretation
print("\n" + "=" * 60)
print("INTERPRETATION")
print("=" * 60)
print("""
The betweenness centrality analysis identifies intersections that act as
critical bottlenecks in Nairobi's road network. These nodes:

1. Lie on the most shortest paths between different parts of the city
2. Would cause the most disruption if closed or congested
3. Are natural candidates for traffic management priority
4. May benefit most from infrastructure improvements

KEY INSIGHTS:
• High centrality nodes are strategic control points
• Disruption at these points affects many routes
• Alternative routes may be significantly longer
• These should be prioritized for:
  - Traffic monitoring
  - Emergency response planning
  - Road maintenance scheduling
  - Congestion management
""")

print("\n" + "=" * 60)
print("✓ Centrality analysis complete!")
print("=" * 60)
print("\nGenerated files:")
print("  1. critical_intersections.csv - Data on top critical nodes")
print("  2. centrality_network_map.png - Full network with centrality colors")
print("  3. centrality_distribution.png - Statistical distribution charts")
print("  4. critical_nodes_geographic.png - Geographic map of top 20 nodes")
print("=" * 60)