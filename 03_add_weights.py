import osmnx as ox
import networkx as nx
import numpy as np

def safe_float(value, default=0.0):
    """Safely convert a value to float"""
    try:
        if value is None or value == '':
            return default
        return float(value)
    except (ValueError, TypeError):
        return default

print("FIXING NETWORK WEIGHTS")
print("=" * 60)

# Load original network
print("\n1. Loading original network...")
try:
    G = ox.load_graphml('nairobi_network.graphml')
    print(f"   ✓ Loaded: {G.number_of_nodes():,} nodes, {G.number_of_edges():,} edges")
except FileNotFoundError:
    print("   ✗ nairobi_network.graphml not found!")
    print("   Please run 01_download_data.py first")
    exit(1)

print(f"   Graph type: {type(G).__name__}")
print(f"   Is directed: {G.is_directed()}")
print(f"   Is multigraph: {G.is_multigraph()}")

# Check edge attributes before
print("\n2. Checking edge attributes (BEFORE cleaning)...")
sample_edge = list(G.edges(data=True, keys=True))[0]
print(f"   Sample edge attributes: {list(sample_edge[3].keys())}")
print(f"   Sample values:")
for key, value in list(sample_edge[3].items())[:5]:
    print(f"     {key}: {value} (type: {type(value).__name__})")

# Add speeds if not present
print("\n3. Adding edge speeds...")
try:
    G = ox.add_edge_speeds(G)
    print("   ✓ Speeds added")
except Exception as e:
    print(f"   ⚠️ Could not add speeds: {e}")
    print("   Will use default speeds instead")

# Add travel times if not present
print("\n4. Adding travel times...")
try:
    G = ox.add_edge_travel_times(G)
    print("   ✓ Travel times added")
except Exception as e:
    print(f"   ⚠️ Could not add travel times: {e}")
    print("   Will calculate manually")

# Clean and standardize ALL edge attributes
print("\n5. Cleaning and standardizing edge attributes...")
edges_processed = 0
edges_with_issues = 0

for u, v, key, data in G.edges(data=True, keys=True):
    edges_processed += 1
    had_issue = False
    
    # Ensure 'length' exists and is numeric
    if 'length' not in data or data['length'] in [None, '', 'None']:
        # Calculate from node coordinates
        try:
            node_u = G.nodes[u]
            node_v = G.nodes[v]
            
            y1, x1 = safe_float(node_u.get('y', 0)), safe_float(node_u.get('x', 0))
            y2, x2 = safe_float(node_v.get('y', 0)), safe_float(node_v.get('x', 0))
            
            # Haversine formula for accurate distance
            from math import radians, cos, sin, asin, sqrt
            
            lon1, lat1, lon2, lat2 = map(radians, [x1, y1, x2, y2])
            dlon = lon2 - lon1
            dlat = lat2 - lat1
            a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
            c = 2 * asin(sqrt(a))
            r = 6371000  # Radius of earth in meters
            
            length_meters = c * r
            data['length'] = float(length_meters)
            had_issue = True
        except:
            data['length'] = 100.0  # Default 100m
            had_issue = True
    else:
        # Convert to float if it's a string
        data['length'] = safe_float(data['length'], 100.0)
    
    # Calculate length in kilometers
    length_meters = safe_float(data.get('length', 100.0))
    data['length_km'] = float(length_meters / 1000.0)
    
    # Determine speed
    # Check for speed_kph, maxspeed, or use highway type
    if 'speed_kph' in data and data['speed_kph']:
        speed_kph = safe_float(data['speed_kph'], 25.0)
    elif 'maxspeed' in data and data['maxspeed']:
        try:
            maxspeed_str = str(data['maxspeed'])
            # Handle different formats: "50", "50 mph", ["50", "60"]
            if isinstance(data['maxspeed'], list):
                maxspeed_str = data['maxspeed'][0]
            speed_kph = safe_float(maxspeed_str.split()[0], 25.0)
            # Convert mph to kph if needed
            if 'mph' in maxspeed_str.lower():
                speed_kph = speed_kph * 1.60934
        except:
            speed_kph = 25.0
    else:
        # Default speeds based on highway type
        highway = data.get('highway', 'unclassified')
        if isinstance(highway, list):
            highway = highway[0]
        
        speed_map = {
            'motorway': 80,
            'trunk': 60,
            'primary': 50,
            'secondary': 40,
            'tertiary': 30,
            'residential': 20,
            'unclassified': 25,
            'service': 15,
            'living_street': 10
        }
        speed_kph = speed_map.get(highway, 25)
    
    # Adjust for Nairobi traffic (reduce speeds by 30%)
    speed_kph = speed_kph * 0.7
    data['speed_kph'] = float(speed_kph)
    
    # Calculate travel time
    if speed_kph > 0:
        travel_time_hours = data['length_km'] / speed_kph
        travel_time_minutes = travel_time_hours * 60
        travel_time_seconds = travel_time_minutes * 60
    else:
        travel_time_minutes = 1.0
        travel_time_seconds = 60.0
    
    data['travel_time_min'] = float(travel_time_minutes)
    data['travel_time'] = float(travel_time_seconds)
    
    if had_issue:
        edges_with_issues += 1
    
    if edges_processed % 1000 == 0:
        print(f"   Processed {edges_processed:,} edges...", end='\r')

print(f"\n   ✓ Processed {edges_processed:,} edges")
if edges_with_issues > 0:
    print(f"   ⚠️ Fixed {edges_with_issues:,} edges with missing/invalid data")

# Verify the fix
print("\n6. Verifying edge attributes (AFTER cleaning)...")
sample_edge = list(G.edges(data=True, keys=True))[0]
u, v, key, data = sample_edge
print(f"   Sample edge: {u} → {v}")
print(f"   Attributes after cleaning:")
for attr in ['length', 'length_km', 'speed_kph', 'travel_time_min', 'travel_time']:
    if attr in data:
        value = data[attr]
        print(f"     {attr}: {value:.4f} (type: {type(value).__name__})")

# Save the cleaned network
print("\n7. Saving cleaned network...")
output_file = 'nairobi_network_weighted.graphml'
ox.save_graphml(G, filepath=output_file)
print(f"   ✓ Saved to '{output_file}'")

# Statistics
print("\n8. Network Statistics:")
all_lengths = [data['length_km'] for _, _, data in G.edges(data=True)]
all_times = [data['travel_time_min'] for _, _, data in G.edges(data=True)]
all_speeds = [data['speed_kph'] for _, _, data in G.edges(data=True)]

print(f"   Edge lengths (km):")
print(f"     Mean: {np.mean(all_lengths):.3f}")
print(f"     Median: {np.median(all_lengths):.3f}")
print(f"     Max: {np.max(all_lengths):.3f}")
print(f"   Travel times (min):")
print(f"     Mean: {np.mean(all_times):.3f}")
print(f"     Median: {np.median(all_times):.3f}")
print(f"     Max: {np.max(all_times):.3f}")
print(f"   Speeds (km/h):")
print(f"     Mean: {np.mean(all_speeds):.3f}")
print(f"     Median: {np.median(all_speeds):.3f}")
print(f"     Min: {np.min(all_speeds):.3f}")

print("\n" + "=" * 60)
print("✓ Network weights fixed successfully!")
print("You can now run the shortest path analysis script.")
print("=" * 60)