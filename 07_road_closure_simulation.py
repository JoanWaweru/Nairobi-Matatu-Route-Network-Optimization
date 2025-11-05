import osmnx as ox
import networkx as nx
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

def safe_float(value, default=0.0):
    """Safely convert a value to float"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

print("=" * 60)
print("IMPROVED ROAD CLOSURE IMPACT SIMULATION")
print("=" * 60)

# Load network and data
print("\n1. Loading network and data...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
hubs_df = pd.read_csv('matatu_hubs.csv')
critical_df = pd.read_csv('critical_intersections.csv')

# Convert to undirected
print("\n2. Preparing network...")
G_undirected = ox.convert.to_undirected(G)

# Fix string weights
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

# Create hub dictionary
hub_dict = {name: int(node_id) for name, node_id in zip(hubs_df['name'], hubs_df['node_id'])}

print("\n" + "=" * 60)
print("STRATEGY: Test routes through EASTERN Nairobi")
print("=" * 60)
print("\nKangundo Road serves eastern estates. Testing routes:")
print("  • From eastern hubs (Kayole, Embakasi, Dandora)")
print("  • To western/central hubs (CBD, Westlands, Karen)")
print()

# Better test routes that actually use Kangundo Road
test_routes = [
    # Eastern routes (likely to use Kangundo Road)
    ('Kayole', 'CBD'),
    ('Embakasi', 'CBD'),
    ('Dandora', 'CBD'),
    ('Buruburu', 'CBD'),
    ('Kayole', 'Westlands'),
    ('Embakasi', 'Westlands'),
    ('Kayole', 'Karen'),
    ('Dandora', 'Westlands'),
    ('Buruburu', 'Westlands'),
    # Also test some original routes
    ('CBD', 'Rongai'),
    ('CBD', 'Thika Road Mall'),
    ('Westlands', 'Eastleigh'),
]

print("=" * 60)
print("BASELINE MEASUREMENTS")
print("=" * 60)

baseline_times = {}
baseline_distances = {}
baseline_paths = {}

print("\nCalculating baseline routes...\n")

for origin, destination in test_routes:
    origin_node = hub_dict.get(origin)
    dest_node = hub_dict.get(destination)
    
    if origin_node is None or dest_node is None:
        print(f"⚠️  Skipping {origin:15s} → {destination:15s} (hub not found)")
        continue
    
    try:
        path = nx.shortest_path(
            G_undirected, 
            origin_node, 
            dest_node, 
            weight='travel_time_min'
        )
        
        total_time = 0.0
        total_distance = 0.0
        
        for i in range(len(path) - 1):
            node_u = path[i]
            node_v = path[i + 1]
            
            if G_undirected.has_edge(node_u, node_v):
                edge_dict = G_undirected[node_u][node_v]
                edge_key = list(edge_dict.keys())[0]
                edge_data = edge_dict[edge_key]
                
                total_time += edge_data.get('travel_time_min', 0.0)
                total_distance += edge_data.get('length_km', 0.0)
        
        baseline_times[(origin, destination)] = total_time
        baseline_distances[(origin, destination)] = total_distance
        baseline_paths[(origin, destination)] = path
        
        # Check if this route uses any critical nodes
        critical_nodes_on_route = []
        for node in path:
            if node in critical_df['Node ID'].values:
                rank = critical_df[critical_df['Node ID'] == node]['Rank'].iloc[0]
                critical_nodes_on_route.append(int(rank))
        
        critical_str = f"[Critical: {critical_nodes_on_route}]" if critical_nodes_on_route else ""
        print(f"✓ {origin:15s} → {destination:15s}: {total_time:6.2f} min, {total_distance:6.2f} km {critical_str}")
        
    except nx.NetworkXNoPath:
        print(f"✗ {origin:15s} → {destination:15s}: NO PATH")

print("\n" + "=" * 60)
print("SIMULATING CRITICAL NODE CLOSURES")
print("=" * 60)

# Test top 10 critical nodes
top_critical_nodes = critical_df.head(10)

all_results = []
closure_summaries = []

for idx, critical_row in top_critical_nodes.iterrows():
    critical_node = int(critical_row['Node ID'])
    rank = int(critical_row['Rank'])
    centrality = critical_row['Betweenness Centrality']
    street = critical_row.get('Street', 'Unknown')
    
    print(f"\n{'='*60}")
    print(f"CLOSURE #{rank}: Node {critical_node} ({street})")
    print(f"{'='*60}")
    
    # Check which baseline routes use this node
    routes_using_node = []
    for (origin, dest), path in baseline_paths.items():
        if critical_node in path:
            routes_using_node.append(f"{origin}→{dest}")
    
    if routes_using_node:
        print(f"Routes that pass through this node: {', '.join(routes_using_node)}")
    else:
        print("⚠️  NONE of the test routes pass through this node!")
        print("   (This explains why centrality is high but our specific routes aren't affected)")
    
    # Create simulation graph
    G_sim = G_undirected.copy()
    
    if critical_node not in G_sim.nodes():
        print(f"⚠️  Node not in graph, skipping...")
        continue
    
    G_sim.remove_node(critical_node)
    
    # Track impacts
    routes_affected = 0
    routes_disconnected = 0
    total_delay = 0.0
    max_delay = 0.0
    worst_route = None
    
    # Test impact on each route
    for origin, destination in test_routes:
        origin_node = hub_dict.get(origin)
        dest_node = hub_dict.get(destination)
        
        baseline_time = baseline_times.get((origin, destination))
        baseline_path = baseline_paths.get((origin, destination))
        
        if baseline_time is None or baseline_path is None:
            continue
        
        # Skip if origin or destination was the closed node
        if origin_node == critical_node or dest_node == critical_node:
            continue
        
        # Check if this route used the closed node
        was_affected = critical_node in baseline_path
        
        try:
            new_path = nx.shortest_path(
                G_sim, 
                origin_node, 
                dest_node, 
                weight='travel_time_min'
            )
            
            new_time = 0.0
            for i in range(len(new_path) - 1):
                node_u = new_path[i]
                node_v = new_path[i + 1]
                
                if G_sim.has_edge(node_u, node_v):
                    edge_dict = G_sim[node_u][node_v]
                    edge_key = list(edge_dict.keys())[0]
                    edge_data = edge_dict[edge_key]
                    new_time += edge_data.get('travel_time_min', 0.0)
            
            delay = new_time - baseline_time
            pct_increase = (delay / baseline_time) * 100 if baseline_time > 0 else 0
            
            if was_affected:
                routes_affected += 1
                total_delay += delay
                
                if delay > max_delay:
                    max_delay = delay
                    worst_route = (origin, destination)
                
                if delay > 2:
                    status = "🔴 MAJOR"
                elif delay > 0.5:
                    status = "🟡 MODERATE"
                else:
                    status = "🟢 MINOR"
                    
                print(f"  {status:12s} {origin:15s} → {destination:15s}: +{delay:5.2f} min (+{pct_increase:5.1f}%)")
            
            all_results.append({
                'Closed Node': critical_node,
                'Rank': rank,
                'Street': street,
                'Centrality': centrality,
                'Route': f"{origin} → {destination}",
                'Baseline (min)': baseline_time,
                'After Closure (min)': new_time,
                'Delay (min)': delay,
                'Delay (%)': pct_increase,
                'Was Affected': was_affected
            })
            
        except nx.NetworkXNoPath:
            routes_disconnected += 1
            print(f"  🔴 DISCONNECTED  {origin:15s} → {destination:15s}")
            
            all_results.append({
                'Closed Node': critical_node,
                'Rank': rank,
                'Street': street,
                'Centrality': centrality,
                'Route': f"{origin} → {destination}",
                'Baseline (min)': baseline_time,
                'After Closure (min)': 'DISCONNECTED',
                'Delay (min)': 'N/A',
                'Delay (%)': 'N/A',
                'Was Affected': True
            })
    
    avg_delay = total_delay / routes_affected if routes_affected > 0 else 0
    
    if routes_affected > 0 or routes_disconnected > 0:
        print(f"\n  IMPACT:")
        print(f"    Routes affected: {routes_affected}")
        print(f"    Routes disconnected: {routes_disconnected}")
        print(f"    Average delay: {avg_delay:.2f} min")
        print(f"    Maximum delay: {max_delay:.2f} min")
    else:
        print(f"\n  No impact on tested routes")
    
    closure_summaries.append({
        'Rank': rank,
        'Node': critical_node,
        'Street': street,
        'Centrality': centrality,
        'Routes Affected': routes_affected,
        'Routes Disconnected': routes_disconnected,
        'Avg Delay (min)': avg_delay,
        'Max Delay (min)': max_delay
    })

# Save results
print("\n" + "=" * 60)
print("SAVING RESULTS")
print("=" * 60)

results_df = pd.DataFrame(all_results)
results_df.to_csv('closure_simulation_results_improved.csv', index=False)
print("✓ Results saved to 'closure_simulation_results_improved.csv'")

summary_df = pd.DataFrame(closure_summaries)
summary_df.to_csv('closure_summary_improved.csv', index=False)
print("✓ Summary saved to 'closure_summary_improved.csv'")

# Analysis
print("\n" + "=" * 60)
print("ANALYSIS & INTERPRETATION")
print("=" * 60)

numeric_results = results_df[results_df['Delay (min)'] != 'N/A'].copy()
numeric_results['Delay (min)'] = pd.to_numeric(numeric_results['Delay (min)'])

affected_results = numeric_results[numeric_results['Was Affected'] == True]

print(f"\nTotal route-closure combinations tested: {len(results_df)}")
print(f"Routes actually passing through closed nodes: {len(affected_results)}")
print(f"Routes with measurable delays: {len(affected_results[affected_results['Delay (min)'] > 0])}")
print(f"Routes disconnected: {len(results_df[results_df['After Closure (min)'] == 'DISCONNECTED'])}")

if not affected_results.empty and len(affected_results[affected_results['Delay (min)'] > 0]) > 0:
    delayed = affected_results[affected_results['Delay (min)'] > 0]
    print(f"\nDelay Statistics (for affected routes):")
    print(f"  Average delay: {delayed['Delay (min)'].mean():.2f} minutes")
    print(f"  Maximum delay: {delayed['Delay (min)'].max():.2f} minutes")
    print(f"  Average % increase: {delayed['Delay (%)'].mean():.1f}%")

print("\n" + "=" * 60)
print("KEY INSIGHT")
print("=" * 60)
print("""
The critical Kangundo Road nodes have HIGH CENTRALITY but may show
LOW IMPACT on our specific test routes because:

1. They serve DIFFERENT traffic patterns (eastern suburbs to various
   destinations, not just our specific hub-to-hub routes)

2. High centrality measures importance across ALL possible paths in
   the network, not just the routes we tested

3. The network has good REDUNDANCY - alternative routes exist even
   when critical nodes are closed

4. To see full impact, we'd need to test routes from/to more locations
   near Kangundo Road (e.g., specific estates like Umoja, Komarock)

RECOMMENDATION: Kangundo Road is still critical for:
  • Residents of eastern Nairobi suburbs
  • Traffic patterns not captured in major hub-to-hub routes
  • Overall network efficiency (even if alternatives exist)
""")

# Create visualizations
print("=" * 60)
print("CREATING VISUALIZATIONS")
print("=" * 60)

fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Plot 1: Routes affected
ax1 = axes[0, 0]
ax1.bar(range(len(summary_df)), summary_df['Routes Affected'], color='coral')
ax1.set_xlabel('Closure Rank', fontsize=11)
ax1.set_ylabel('Routes Affected', fontsize=11)
ax1.set_title('Routes Affected by Each Closure', fontsize=12, fontweight='bold')
ax1.grid(axis='y', alpha=0.3)

# Plot 2: Average delays
ax2 = axes[0, 1]
colors = ['steelblue' if x > 0 else 'lightgray' for x in summary_df['Avg Delay (min)']]
ax2.bar(range(len(summary_df)), summary_df['Avg Delay (min)'], color=colors)
ax2.set_xlabel('Closure Rank', fontsize=11)
ax2.set_ylabel('Avg Delay (minutes)', fontsize=11)
ax2.set_title('Average Delay per Closure', fontsize=12, fontweight='bold')
ax2.grid(axis='y', alpha=0.3)

# Plot 3: Centrality vs Impact
ax3 = axes[1, 0]
ax3.scatter(summary_df['Centrality'], summary_df['Routes Affected'], 
           s=100, alpha=0.6, color='purple')
ax3.set_xlabel('Betweenness Centrality', fontsize=11)
ax3.set_ylabel('Routes Affected', fontsize=11)
ax3.set_title('Centrality vs Actual Impact', fontsize=12, fontweight='bold')
ax3.grid(True, alpha=0.3)

# Plot 4: Summary text
ax4 = axes[1, 1]
ax4.axis('off')

total_affected = summary_df['Routes Affected'].sum()
total_disconnected = summary_df['Routes Disconnected'].sum()
avg_delay_overall = summary_df[summary_df['Avg Delay (min)'] > 0]['Avg Delay (min)'].mean()

summary_text = f"""
CLOSURE SIMULATION SUMMARY

Test Routes: {len(test_routes)}
Critical Nodes Tested: {len(summary_df)}

Impact Results:
  • Total route-impacts: {total_affected}
  • Routes disconnected: {total_disconnected}
  • Avg delay (when affected): 
    {avg_delay_overall:.2f} min

Note: High centrality doesn't always
mean high impact on specific routes.
Centrality measures importance across
the ENTIRE network, not just tested
routes.

Network has good redundancy -
alternative paths exist!
"""

ax4.text(0.1, 0.5, summary_text, fontsize=10, family='monospace',
         verticalalignment='center', bbox=dict(boxstyle='round', 
         facecolor='wheat', alpha=0.5))

plt.tight_layout()
plt.savefig('closure_analysis_improved.png', dpi=300, bbox_inches='tight')
print("✓ Saved: 'closure_analysis_improved.png'")

print("\n" + "=" * 60)
print("✓ SIMULATION COMPLETE!")
print("=" * 60)