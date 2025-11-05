import osmnx as ox
import networkx as nx
import pandas as pd
import folium
from folium import plugins
import json

def safe_float(value, default=0.0):
    """Safely convert a value to float"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

print("=" * 60)
print("INTERACTIVE NETWORK VISUALIZATION")
print("=" * 60)

# Load all data
print("\n1. Loading data...")
G = ox.load_graphml('nairobi_network_weighted.graphml')
hubs_df = pd.read_csv('matatu_hubs.csv')
critical_df = pd.read_csv('critical_intersections.csv')
shortest_paths_df = pd.read_csv('shortest_paths_analysis.csv')

try:
    closure_summary_df = pd.read_csv('closure_summary.csv')
    has_closure_data = True
except:
    has_closure_data = False
    print("   ⚠️ Closure simulation data not found, will skip")

print(f"   ✓ Network: {G.number_of_nodes():,} nodes")
print(f"   ✓ Matatu hubs: {len(hubs_df)}")
print(f"   ✓ Critical nodes: {len(critical_df)}")

# Convert to undirected
G_undirected = ox.convert.to_undirected(G)

# Fix weights
print("\n2. Converting weights...")
for u, v, key, data in G_undirected.edges(data=True, keys=True):
    if 'length_km' in data:
        data['length_km'] = safe_float(data['length_km'], 0.0)
    if 'travel_time_min' in data:
        data['travel_time_min'] = safe_float(data['travel_time_min'], 0.0)

print("   ✓ Weights converted")

print("\n3. Creating interactive map...")

# Create base map centered on Nairobi
nairobi_center = [-1.2864, 36.8172]
m = folium.Map(
    location=nairobi_center,
    zoom_start=12,
    tiles='OpenStreetMap',
    control_scale=True
)

# Add different tile layers
folium.TileLayer('CartoDB positron', name='Light Mode').add_to(m)
folium.TileLayer('CartoDB dark_matter', name='Dark Mode').add_to(m)

# Layer 1: Road Network (sample for performance)
print("   Adding road network...")
road_network_layer = folium.FeatureGroup(name='Road Network', show=False)

edge_count = 0
max_edges = 2000  # Limit for performance

for u, v, key, data in G_undirected.edges(data=True, keys=True):
    if edge_count >= max_edges:
        break
    
    if 'geometry' in data and data['geometry']:
        try:
            coords = [(lat, lon) for lon, lat in data['geometry'].coords]
            
            # Color by road type
            highway = data.get('highway', 'unclassified')
            if isinstance(highway, list):
                highway = highway[0]
            
            color_map = {
                'motorway': '#e74c3c',
                'trunk': '#e67e22',
                'primary': '#3498db',
                'secondary': '#2ecc71',
                'tertiary': '#95a5a6',
            }
            color = color_map.get(highway, '#bdc3c7')
            
            folium.PolyLine(
                coords,
                color=color,
                weight=2,
                opacity=0.6,
                popup=f"{data.get('name', 'Unnamed road')}"
            ).add_to(road_network_layer)
            
            edge_count += 1
        except:
            pass

road_network_layer.add_to(m)
print(f"   ✓ Added {edge_count:,} road segments")

# Layer 2: Matatu Hubs
print("   Adding matatu hubs...")
hubs_layer = folium.FeatureGroup(name='Matatu Hubs', show=True)

for _, hub in hubs_df.iterrows():
    # Create popup content
    popup_html = f"""
    <div style="font-family: Arial; width: 200px;">
        <h4 style="margin: 0; color: #2c3e50;">{hub['name']}</h4>
        <hr style="margin: 5px 0;">
        <p style="margin: 5px 0;"><b>Type:</b> Matatu Hub</p>
        <p style="margin: 5px 0;"><b>Location:</b> {hub['lat']:.4f}, {hub['lon']:.4f}</p>
    </div>
    """
    
    folium.CircleMarker(
        location=[hub['lat'], hub['lon']],
        radius=12,
        popup=folium.Popup(popup_html, max_width=250),
        tooltip=hub['name'],
        color='#3498db',
        fill=True,
        fillColor='#3498db',
        fillOpacity=0.7,
        weight=3
    ).add_to(hubs_layer)
    
    # Add icon
    folium.Marker(
        location=[hub['lat'], hub['lon']],
        icon=folium.DivIcon(html=f"""
            <div style="font-size: 10pt; color: white; font-weight: bold; 
                        background-color: #3498db; padding: 2px 6px; 
                        border-radius: 3px; border: 2px solid white;">
                {hub['name']}
            </div>
        """)
    ).add_to(hubs_layer)

hubs_layer.add_to(m)
print(f"   ✓ Added {len(hubs_df)} matatu hubs")

# Layer 3: Critical Intersections
print("   Adding critical intersections...")
critical_layer = folium.FeatureGroup(name='Critical Intersections', show=True)

# Color scale for centrality
max_centrality = critical_df['Betweenness Centrality'].max()

for _, intersection in critical_df.head(20).iterrows():
    rank = int(intersection['Rank'])
    centrality = intersection['Betweenness Centrality']
    
    # Color based on rank
    if rank <= 5:
        color = '#e74c3c'  # Red for top 5
        size = 15
    elif rank <= 10:
        color = '#e67e22'  # Orange for 6-10
        size = 12
    else:
        color = '#f39c12'  # Yellow for 11-20
        size = 10
    
    # Get closure impact if available
    closure_info = ""
    if has_closure_data:
        closure_data = closure_summary_df[closure_summary_df['Node'] == intersection['Node ID']]
        if not closure_data.empty:
            closure_row = closure_data.iloc[0]
            closure_info = f"""
            <p style="margin: 5px 0;"><b>If Closed:</b></p>
            <ul style="margin: 5px 0; padding-left: 20px;">
                <li>Routes affected: {int(closure_row['Routes Affected'])}</li>
                <li>Avg delay: {closure_row['Avg Delay (min)']:.2f} min</li>
                <li>Max delay: {closure_row['Max Delay (min)']:.2f} min</li>
            </ul>
            """
    
    # Create popup
    popup_html = f"""
    <div style="font-family: Arial; width: 250px;">
        <h4 style="margin: 0; color: {color};">Critical Intersection #{rank}</h4>
        <hr style="margin: 5px 0;">
        <p style="margin: 5px 0;"><b>Node ID:</b> {intersection['Node ID']}</p>
        <p style="margin: 5px 0;"><b>Street:</b> {intersection.get('Street', 'Unknown')}</p>
        <p style="margin: 5px 0;"><b>Centrality:</b> {centrality:.6f}</p>
        <p style="margin: 5px 0;"><b>Location:</b> {intersection['Latitude']:.4f}, {intersection['Longitude']:.4f}</p>
        {closure_info}
        <p style="margin: 5px 0; color: #7f8c8d; font-size: 9pt;">
            <i>High centrality = many routes pass through here</i>
        </p>
    </div>
    """
    
    folium.CircleMarker(
        location=[intersection['Latitude'], intersection['Longitude']],
        radius=size,
        popup=folium.Popup(popup_html, max_width=300),
        tooltip=f"#{rank}: {intersection.get('Street', 'Critical Node')}",
        color=color,
        fill=True,
        fillColor=color,
        fillOpacity=0.8,
        weight=3
    ).add_to(critical_layer)
    
    # Add rank label for top 5
    if rank <= 5:
        folium.Marker(
            location=[intersection['Latitude'], intersection['Longitude']],
            icon=folium.DivIcon(html=f"""
                <div style="font-size: 12pt; color: white; font-weight: bold; 
                            background-color: {color}; padding: 4px 8px; 
                            border-radius: 50%; border: 2px solid white;
                            width: 25px; height: 25px; text-align: center;
                            line-height: 25px;">
                    {rank}
                </div>
            """)
        ).add_to(critical_layer)

critical_layer.add_to(m)
print(f"   ✓ Added {min(20, len(critical_df))} critical intersections")

# Layer 4: Shortest Path Routes
print("   Adding shortest path routes...")
routes_layer = folium.FeatureGroup(name='Sample Routes', show=False)

# Create hub dictionary
hub_dict = {name: int(node_id) for name, node_id in zip(hubs_df['name'], hubs_df['node_id'])}

# Sample routes to visualize
sample_routes = [
    ('CBD', 'Rongai', '#e74c3c'),
    ('CBD', 'Thika Road Mall', '#3498db'),
    ('Westlands', 'Eastleigh', '#2ecc71'),
    ('CBD', 'Karen', '#9b59b6'),
]

for origin, destination, color in sample_routes:
    origin_node = hub_dict.get(origin)
    dest_node = hub_dict.get(destination)
    
    if origin_node and dest_node:
        try:
            path = nx.shortest_path(
                G_undirected,
                origin_node,
                dest_node,
                weight='travel_time_min'
            )
            
            # Get coordinates for path
            path_coords = []
            for node in path:
                node_data = G_undirected.nodes[node]
                lat = node_data.get('y')
                lon = node_data.get('x')
                if lat and lon:
                    path_coords.append([lat, lon])
            
            if path_coords:
                # Get route stats
                route_stats = shortest_paths_df[
                    (shortest_paths_df['Origin'] == origin) & 
                    (shortest_paths_df['Destination'] == destination)
                ]
                
                if not route_stats.empty:
                    stats = route_stats.iloc[0]
                    popup_html = f"""
                    <div style="font-family: Arial; width: 200px;">
                        <h4 style="margin: 0; color: {color};">{origin} → {destination}</h4>
                        <hr style="margin: 5px 0;">
                        <p style="margin: 5px 0;"><b>Distance:</b> {stats['Distance (km)']:.2f} km</p>
                        <p style="margin: 5px 0;"><b>Travel Time:</b> {stats['Travel Time (min)']:.2f} min</p>
                        <p style="margin: 5px 0;"><b>Segments:</b> {int(stats['Num Segments'])}</p>
                        <p style="margin: 5px 0;"><b>Avg Speed:</b> {stats['Avg Speed (km/h)']:.2f} km/h</p>
                    </div>
                    """
                else:
                    popup_html = f"{origin} → {destination}"
                
                folium.PolyLine(
                    path_coords,
                    color=color,
                    weight=4,
                    opacity=0.8,
                    popup=folium.Popup(popup_html, max_width=250),
                    tooltip=f"{origin} → {destination}"
                ).add_to(routes_layer)
        except:
            pass

routes_layer.add_to(m)
print("   ✓ Added sample routes")

# Add legend
print("   Adding legend...")

legend_html = """
<div style="position: fixed; 
            bottom: 50px; left: 50px; width: 280px; 
            background-color: white; border:2px solid grey; 
            z-index:9999; font-size:12px; padding: 10px;
            border-radius: 5px; box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
    <h4 style="margin-top: 0; color: #2c3e50;">Nairobi Matatu Network Analysis</h4>
    <hr style="margin: 5px 0;">
    
    <p style="margin: 8px 0;"><b>Matatu Hubs:</b></p>
    <p style="margin: 5px 0;">
        <span style="display: inline-block; width: 15px; height: 15px; 
                     background-color: #3498db; border-radius: 50%; 
                     border: 2px solid white;"></span>
        Major matatu stages
    </p>
    
    <p style="margin: 8px 0;"><b>Critical Intersections:</b></p>
    <p style="margin: 5px 0;">
        <span style="display: inline-block; width: 15px; height: 15px; 
                     background-color: #e74c3c; border-radius: 50%;"></span>
        Top 5 (Highest priority)
    </p>
    <p style="margin: 5px 0;">
        <span style="display: inline-block; width: 12px; height: 12px; 
                     background-color: #e67e22; border-radius: 50%;"></span>
        Rank 6-10
    </p>
    <p style="margin: 5px 0;">
        <span style="display: inline-block; width: 10px; height: 10px; 
                     background-color: #f39c12; border-radius: 50%;"></span>
        Rank 11-20
    </p>
    
    <hr style="margin: 8px 0;">
    <p style="margin: 5px 0; font-size: 10px; color: #7f8c8d;">
        <i>Click markers for details. Use layer control (top right) to toggle layers.</i>
    </p>
</div>
"""

m.get_root().html.add_child(folium.Element(legend_html))

# Add title
title_html = """
<div style="position: fixed; 
            top: 10px; left: 50px; width: 500px; 
            background-color: rgba(255,255,255,0.9); 
            border:2px solid #2c3e50; z-index:9999; 
            font-size:14px; padding: 15px; border-radius: 5px;
            box-shadow: 2px 2px 6px rgba(0,0,0,0.3);">
    <h2 style="margin: 0; color: #2c3e50;">Nairobi Matatu Route Network Optimization</h2>
    <p style="margin: 5px 0; color: #7f8c8d;">
        Interactive visualization of network analysis results
    </p>
    <p style="margin: 5px 0; font-size: 11px;">
        <b>Network:</b> 36,426 nodes | 
        <b>Small-World σ:</b> 818.88 | 
        <b>Avg Path:</b> 25.6 hops
    </p>
</div>
"""

m.get_root().html.add_child(folium.Element(title_html))

# Add layer control
folium.LayerControl(position='topright', collapsed=False).add_to(m)

# Add fullscreen button
plugins.Fullscreen(
    position='topright',
    title='Fullscreen',
    title_cancel='Exit fullscreen',
    force_separate_button=True
).add_to(m)

# Add measure control
plugins.MeasureControl(
    position='topleft',
    primary_length_unit='kilometers',
    secondary_length_unit='miles',
    primary_area_unit='sqkilometers',
    secondary_area_unit='sqmiles'
).add_to(m)

# Save map
print("\n4. Saving map...")
output_file = 'nairobi_matatu_network_interactive.html'
m.save(output_file)

print(f"   ✓ Saved to '{output_file}'")

# Create a summary statistics file
print("\n5. Creating summary statistics...")

summary_stats = {
    'Network Statistics': {
        'Total Nodes': f"{G.number_of_nodes():,}",
        'Total Edges': f"{G.number_of_edges():,}",
        'Matatu Hubs': len(hubs_df),
        'Critical Intersections Identified': len(critical_df)
    },
    'Small-World Properties': {
        'Small-World Coefficient (σ)': '818.88',
        'Average Path Length': '25.60 hops',
        'Clustering Coefficient': '0.0288',
        'Network Diameter': '81.64 hops'
    },
    'Critical Node (Top Ranked)': {
        'Location': critical_df.iloc[0]['Street'] if len(critical_df) > 0 else 'N/A',
        'Betweenness Centrality': f"{critical_df.iloc[0]['Betweenness Centrality']:.6f}" if len(critical_df) > 0 else 'N/A',
        'Coordinates': f"({critical_df.iloc[0]['Latitude']:.4f}, {critical_df.iloc[0]['Longitude']:.4f})" if len(critical_df) > 0 else 'N/A'
    }
}

if has_closure_data:
    most_impactful = closure_summary_df.loc[closure_summary_df['Avg Delay (min)'].idxmax()]
    summary_stats['Most Impactful Closure'] = {
        'Location': most_impactful['Street'],
        'Average Delay': f"{most_impactful['Avg Delay (min)']:.2f} minutes",
        'Routes Affected': int(most_impactful['Routes Affected']),
        'Routes Disconnected': int(most_impactful['Routes Disconnected'])
    }

# Save summary
with open('network_summary.txt', 'w') as f:
    f.write("=" * 60 + "\n")
    f.write("NAIROBI MATATU NETWORK ANALYSIS SUMMARY\n")
    f.write("=" * 60 + "\n\n")
    
    for section, stats in summary_stats.items():
        f.write(f"{section}:\n")
        f.write("-" * 60 + "\n")
        for key, value in stats.items():
            f.write(f"  {key}: {value}\n")
        f.write("\n")

print("   ✓ Summary saved to 'network_summary.txt'")

print("\n" + "=" * 60)
print("✓ INTERACTIVE VISUALIZATION COMPLETE!")
print("=" * 60)

print(f"\nOpen '{output_file}' in your web browser to explore!")

print("\nGenerated files:")
print(f"  1. {output_file} - Interactive map")
print("  2. network_summary.txt - Summary statistics")

print("\nFeatures:")
print("  • Layer control to toggle different views")
print("  • Click markers for detailed information")
print("  • Measure distances with measure tool")
print("  • Fullscreen mode available")
print("  • Multiple base map options")

print("\n" + "=" * 60)