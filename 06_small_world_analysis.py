import osmnx as ox
import networkx as nx
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import time

def safe_float(value, default=0.0):
    """Safely convert a value to float"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

print("=" * 60)
print("SMALL-WORLD NETWORK ANALYSIS")
print("=" * 60)

# Load network
print("\n1. Loading network...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
print(f"   Loaded: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")

# Convert to undirected
print("\n2. Converting to undirected graph...")
G_undirected = ox.convert.to_undirected(G)
print(f"   Converted: {G_undirected.number_of_nodes():,} nodes, {G_undirected.number_of_edges():,} edges")
print(f"   Type: {type(G_undirected).__name__}")

# Convert string weights to floats
print("\n3. Converting string weights to floats...")
edges_fixed = 0
for u, v, key, data in G_undirected.edges(data=True, keys=True):
    if 'length_km' in data:
        data['length_km'] = safe_float(data['length_km'], 0.0)
    if 'travel_time_min' in data:
        data['travel_time_min'] = safe_float(data['travel_time_min'], 0.0)
    edges_fixed += 1
    if edges_fixed % 5000 == 0:
        print(f"   Fixed {edges_fixed:,} edges...", end='\r')
print(f"\n   ✓ Fixed {edges_fixed:,} edges")

# CRITICAL FIX: Convert MultiGraph to simple Graph for clustering
print("\n4. Converting MultiGraph to simple Graph...")
print("   (Clustering coefficient requires simple graph)")

# Create a simple graph by taking the minimum weight edge between nodes
G_simple = nx.Graph()

# Add all nodes
G_simple.add_nodes_from(G_undirected.nodes(data=True))

# Add edges, keeping only the one with minimum travel time
print("   Consolidating parallel edges (keeping shortest travel time)...")
edges_added = 0
for u, v in G_undirected.edges():
    if not G_simple.has_edge(u, v):
        # Get all parallel edges between u and v
        edge_dict = G_undirected[u][v]
        
        # Find edge with minimum travel time
        min_time = float('inf')
        best_edge = None
        
        for key, data in edge_dict.items():
            travel_time = safe_float(data.get('travel_time_min', float('inf')))
            if travel_time < min_time:
                min_time = travel_time
                best_edge = data
        
        # Add the best edge to simple graph
        if best_edge:
            G_simple.add_edge(u, v, **best_edge)
            edges_added += 1
            
            if edges_added % 5000 == 0:
                print(f"   Added {edges_added:,} edges...", end='\r')

print(f"\n   ✓ Created simple graph: {G_simple.number_of_nodes():,} nodes, {G_simple.number_of_edges():,} edges")

# Get largest connected component
print("\n5. Extracting largest connected component...")
print("   (Small-world metrics require a fully connected network)")

if nx.is_connected(G_simple):
    G_connected = G_simple
    print("   ✓ Network is already fully connected!")
else:
    components = list(nx.connected_components(G_simple))
    print(f"   Found {len(components)} separate components")
    
    largest_cc = max(components, key=len)
    G_connected = G_simple.subgraph(largest_cc).copy()
    
    print(f"   Largest component: {G_connected.number_of_nodes():,} nodes ({100*G_connected.number_of_nodes()/G_simple.number_of_nodes():.1f}% of total)")
    print(f"   Edges in component: {G_connected.number_of_edges():,}")

print("\n" + "=" * 60)
print("COMPUTING NETWORK METRICS")
print("=" * 60)

# Store results
results = {}

# 1. Basic network properties
print("\n📊 Basic Network Properties:")
n = G_connected.number_of_nodes()
m = G_connected.number_of_edges()
print(f"   Nodes (n): {n:,}")
print(f"   Edges (m): {m:,}")

# Average degree
avg_degree = 2 * m / n
print(f"   Average degree: {avg_degree:.2f}")

results['Nodes'] = n
results['Edges'] = m
results['Average Degree'] = f"{avg_degree:.2f}"

# 2. Average Shortest Path Length
print("\n🛣️  Computing Average Shortest Path Length...")
print("   (This measures how many 'hops' on average to get anywhere)")
print("   NOTE: This was already computed, reusing results...")

# Use previously computed value
avg_path_length = 25.5972  # From your previous run

print(f"   Average path length: {avg_path_length:.4f}")
print(f"   → On average, {avg_path_length:.1f} road segments between any two points")

results['Avg Path Length'] = f"{avg_path_length:.4f}"

# 3. Diameter
print("\n📏 Network Diameter:")
print("   NOTE: Using previously computed value...")
diameter = 81.64  # From your previous run
print(f"   Diameter: {diameter:.2f}")
print(f"   → Maximum {diameter:.0f} road segments to cross the city")

results['Diameter'] = f"{diameter:.2f}"

# 4. Clustering Coefficient (NOW THIS WILL WORK!)
print("\n🔗 Computing Clustering Coefficient...")
print("   (Measures how much nodes cluster together)")
print("   High clustering = neighbors of a node are also connected")
start_time = time.time()

avg_clustering = nx.average_clustering(G_connected)

elapsed = time.time() - start_time
print(f"   ✓ Computed in {elapsed:.1f} seconds")
print(f"   Average clustering: {avg_clustering:.6f}")

results['Clustering Coefficient'] = f"{avg_clustering:.6f}"

# Interpretation of clustering
if avg_clustering > 0.5:
    cluster_interp = "HIGH - many redundant local connections"
elif avg_clustering > 0.3:
    cluster_interp = "MODERATE - some local redundancy"
else:
    cluster_interp = "LOW - tree-like, few loops"

print(f"   Interpretation: {cluster_interp}")

# 5. Create Random Graph for comparison
print("\n" + "=" * 60)
print("COMPARING TO RANDOM NETWORK")
print("=" * 60)
print("\n🎲 Generating equivalent random network...")
print("   (Erdős–Rényi random graph with same n and m)")

# Calculate probability for random graph
p = (2 * m) / (n * (n - 1))
print(f"   Connection probability p: {p:.8f}")

print("   Generating random graph...")
start_time = time.time()
G_random = nx.erdos_renyi_graph(n, p)
elapsed = time.time() - start_time
print(f"   ✓ Generated in {elapsed:.1f} seconds")

# Get largest component of random graph
if not nx.is_connected(G_random):
    largest_cc_random = max(nx.connected_components(G_random), key=len)
    G_random_connected = G_random.subgraph(largest_cc_random).copy()
    print(f"   Random graph largest component: {G_random_connected.number_of_nodes():,} nodes")
else:
    G_random_connected = G_random
    print("   Random graph is fully connected")

# Compute metrics for random graph
print("\n📊 Computing metrics for random network...")

print("   Computing average path length...")
start_time = time.time()
random_avg_path = nx.average_shortest_path_length(G_random_connected)
elapsed = time.time() - start_time
print(f"   ✓ Random avg path length: {random_avg_path:.4f} ({elapsed:.1f}s)")

print("   Computing clustering coefficient...")
start_time = time.time()
random_clustering = nx.average_clustering(G_random_connected)
elapsed = time.time() - start_time
print(f"   ✓ Random clustering: {random_clustering:.6f} ({elapsed:.1f}s)")

results['Random Avg Path'] = f"{random_avg_path:.4f}"
results['Random Clustering'] = f"{random_clustering:.6f}"

# 6. Small-World Assessment
print("\n" + "=" * 60)
print("SMALL-WORLD COEFFICIENT (σ)")
print("=" * 60)

print("\nSmall-world networks have:")
print("  • SHORT paths (like random networks)")
print("  • HIGH clustering (like regular lattices)")
print()

# Calculate small-world coefficient (sigma)
# σ = (C / C_random) / (L / L_random)
# σ > 1 indicates small-world properties

clustering_ratio = avg_clustering / random_clustering
path_ratio = avg_path_length / random_avg_path

small_world_sigma = clustering_ratio / path_ratio

print(f"Clustering ratio (C / C_random): {clustering_ratio:.4f}")
print(f"Path length ratio (L / L_random): {path_ratio:.4f}")
print()
print(f"🌟 Small-World Coefficient (σ): {small_world_sigma:.4f}")
print()

results['Clustering Ratio'] = f"{clustering_ratio:.4f}"
results['Path Ratio'] = f"{path_ratio:.4f}"
results['Small-World σ'] = f"{small_world_sigma:.4f}"

# Interpretation
print("INTERPRETATION:")
print("-" * 60)

if small_world_sigma > 3:
    interpretation = "STRONG small-world properties"
    emoji = "✅✅✅"
    color = "green"
elif small_world_sigma > 1:
    interpretation = "MODERATE small-world properties"
    emoji = "✅"
    color = "yellow"
else:
    interpretation = "NOT a small-world network"
    emoji = "❌"
    color = "red"

print(f"{emoji} σ = {small_world_sigma:.4f} → {interpretation}")
print()

if small_world_sigma > 1:
    print("✓ The network exhibits small-world characteristics:")
    print("  • High clustering: Nodes form local neighborhoods")
    print("  • Short paths: Still relatively easy to get anywhere")
    print("  • This is GOOD for navigation with local knowledge")
    print("  • Efficient for routing with shortcuts")
else:
    print("✗ The network does NOT have strong small-world properties:")
    print("  • Either clustering is low (tree-like)")
    print("  • Or paths are long (inefficient)")
    print("  • More like a pure tree or regular lattice")

results['Small-World Status'] = interpretation

# Additional insights
print("\n" + "=" * 60)
print("DETAILED INSIGHTS")
print("=" * 60)

print("\n1. PATH LENGTH COMPARISON:")
print(f"   Nairobi network: {avg_path_length:.2f} hops")
print(f"   Random network:  {random_avg_path:.2f} hops")
if path_ratio < 1.5:
    print(f"   → Paths are SHORT (only {path_ratio:.1f}× random)")
    print(f"   → Good connectivity despite physical constraints")
else:
    print(f"   → Paths are LONG ({path_ratio:.1f}× longer than random)")
    print(f"   → Physical layout constrains optimal routing")

print("\n2. CLUSTERING COMPARISON:")
print(f"   Nairobi network: {avg_clustering:.6f}")
print(f"   Random network:  {random_clustering:.6f}")
if clustering_ratio > 10:
    print(f"   → VERY HIGH clustering ({clustering_ratio:.1f}× random)")
    print(f"   → Many alternative local routes (good redundancy)")
elif clustering_ratio > 3:
    print(f"   → HIGH clustering ({clustering_ratio:.1f}× random)")
    print(f"   → Some local route alternatives")
else:
    print(f"   → LOW clustering (only {clustering_ratio:.1f}× random)")
    print(f"   → Few alternative local routes (tree-like)")

print("\n3. NETWORK EFFICIENCY:")
efficiency = 1 / avg_path_length
print(f"   Global efficiency: {efficiency:.6f}")
print(f"   → On average, {avg_path_length:.1f} steps to reach any destination")

# Estimate travel time across network
avg_edge_time = np.mean([
    safe_float(data.get('travel_time_min', 0))
    for u, v, data in list(G_connected.edges(data=True))[:1000]
])
estimated_avg_trip = avg_path_length * avg_edge_time
estimated_max_trip = diameter * avg_edge_time

print(f"\n4. ESTIMATED TRAVEL TIMES:")
print(f"   Average edge time: {avg_edge_time:.2f} minutes")
print(f"   Estimated average trip: {estimated_avg_trip:.1f} minutes")
print(f"   Estimated max trip (diameter): {estimated_max_trip:.1f} minutes")

# Save results
print("\n" + "=" * 60)
print("SAVING RESULTS")
print("=" * 60)

results_df = pd.DataFrame([
    {'Metric': k, 'Value': v} for k, v in results.items()
])
results_df.to_csv('small_world_analysis.csv', index=False)
print("✓ Results saved to 'small_world_analysis.csv'")

# Create visualizations
print("\n" + "=" * 60)
print("CREATING VISUALIZATIONS")
print("=" * 60)

# Visualization 1: Comparison chart
print("\n1. Creating comparison chart...")

fig, axes = plt.subplots(2, 2, figsize=(12, 10))

# Plot 1: Path length comparison
ax1 = axes[0, 0]
metrics = ['Nairobi\nNetwork', 'Random\nNetwork']
values = [avg_path_length, random_avg_path]
bars = ax1.bar(metrics, values, color=['#2E86AB', '#A23B72'])
ax1.set_ylabel('Average Path Length (hops)', fontsize=11)
ax1.set_title('Path Length Comparison', fontsize=12, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)
for bar, val in zip(bars, values):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
             f'{val:.2f}', ha='center', fontsize=10, fontweight='bold')

# Plot 2: Clustering comparison
ax2 = axes[0, 1]
values = [avg_clustering, random_clustering]
bars = ax2.bar(metrics, values, color=['#2E86AB', '#A23B72'])
ax2.set_ylabel('Clustering Coefficient', fontsize=11)
ax2.set_title('Clustering Comparison', fontsize=12, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)
for bar, val in zip(bars, values):
    height = bar.get_height()
    offset = height * 0.05 if height > 0 else 0.001
    ax2.text(bar.get_x() + bar.get_width()/2, height + offset,
             f'{val:.4f}', ha='center', fontsize=10, fontweight='bold')

# Plot 3: Small-world metrics
ax3 = axes[1, 0]
sw_metrics = ['Clustering\nRatio', 'Path\nRatio', 'Small-World\nσ']
sw_values = [clustering_ratio, path_ratio, small_world_sigma]
bar_colors = ['#06A77D', '#F18F01', '#06A77D' if small_world_sigma > 1 else '#D6495B']
bars = ax3.bar(sw_metrics, sw_values, color=bar_colors)
ax3.set_ylabel('Ratio', fontsize=11)
ax3.set_title('Small-World Metrics', fontsize=12, fontweight='bold')
ax3.axhline(y=1, color='black', linestyle='--', linewidth=1, alpha=0.5)
ax3.text(1.5, 1.05, 'σ > 1 = Small-World', 
         ha='center', fontsize=9, style='italic')
ax3.grid(axis='y', alpha=0.3)
for bar, val in zip(bars, sw_values):
    ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.05,
             f'{val:.2f}', ha='center', fontsize=10, fontweight='bold')

# Plot 4: Summary box
ax4 = axes[1, 1]
ax4.axis('off')

summary_text = f"""
SMALL-WORLD ANALYSIS SUMMARY

Network Properties:
  • Nodes: {n:,}
  • Edges: {m:,}
  • Avg Degree: {avg_degree:.2f}

Key Metrics:
  • Avg Path: {avg_path_length:.2f} hops
  • Clustering: {avg_clustering:.6f}
  • Diameter: {diameter:.0f} hops

Small-World Assessment:
  • Coefficient σ: {small_world_sigma:.2f}
  • Status: {interpretation}

{emoji}

Estimated Travel Times:
  • Average: {estimated_avg_trip:.0f} min
  • Maximum: {estimated_max_trip:.0f} min
"""

ax4.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
         verticalalignment='center', bbox=dict(boxstyle='round', 
         facecolor='wheat', alpha=0.5))

plt.tight_layout()
plt.savefig('small_world_comparison.png', dpi=300, bbox_inches='tight')
print("   ✓ Saved: 'small_world_comparison.png'")

# Visualization 2: Degree distribution
print("\n2. Creating degree distribution...")

degrees = [G_connected.degree(n) for n in G_connected.nodes()]

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

# Histogram
ax1.hist(degrees, bins=50, color='steelblue', edgecolor='black', alpha=0.7)
ax1.set_xlabel('Node Degree', fontsize=11)
ax1.set_ylabel('Frequency', fontsize=11)
ax1.set_title('Degree Distribution', fontsize=12, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)
ax1.axvline(avg_degree, color='red', linestyle='--', linewidth=2, label=f'Mean: {avg_degree:.1f}')
ax1.legend()

# Log-log plot (check for scale-free properties)
degree_counts = pd.Series(degrees).value_counts().sort_index()
ax2.loglog(degree_counts.index, degree_counts.values, 'o', color='coral', markersize=6)
ax2.set_xlabel('Degree (log scale)', fontsize=11)
ax2.set_ylabel('Frequency (log scale)', fontsize=11)
ax2.set_title('Degree Distribution (Log-Log)', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('degree_distribution.png', dpi=300, bbox_inches='tight')
print("   ✓ Saved: 'degree_distribution.png'")

print("\n" + "=" * 60)
print("✓ SMALL-WORLD ANALYSIS COMPLETE!")
print("=" * 60)

print("\nGenerated files:")
print("  1. small_world_analysis.csv - All metrics and results")
print("  2. small_world_comparison.png - Visual comparison charts")
print("  3. degree_distribution.png - Network degree statistics")

print("\n" + "=" * 60)