# 🚌 Nairobi Matatu Route Network Optimization

A comprehensive network analysis of Nairobi's public transportation routes using graph theory and network science to identify critical infrastructure, optimize routes, and assess network resilience.

![Network Analysis](centrality_network_map.png)

## 📋 Project Overview

This project models Nairobi's matatu (public transport) routes as a network and analyzes:
- **Shortest paths** between major hubs
- **Critical intersections** using betweenness centrality
- **Small-world properties** of the road network
- **Impact of road closures** on traffic flow

## 🎯 Key Findings

### 1. **Network Structure: Exceptional Small-World Properties**
- **Small-world coefficient (σ) = 818.88** (extremely strong)
- **1,889× more clustering** than random networks
- **Efficient local redundancy** with good global connectivity

### 2. **Critical Infrastructure: Kangundo Road Corridor**
- **Top 20 critical nodes** all located on Kangundo Road
- **Highest centrality: 0.191887** (65× average node importance)
- Serves eastern Nairobi suburbs (Kayole, Umoja, Donholm, Embakasi)

### 3. **Network Resilience: Good**
- Alternative routes exist even when critical nodes closed
- High centrality ≠ always high impact on specific routes
- Local critical nodes vs. highway critical nodes

### 4. **Travel Times**
- **Average trip:** 19.4 minutes between major hubs
- **Average distance:** 13.2 km
- **Network diameter:** 81.64 hops (max city crossing)

## 📊 Analyses Performed

### 1. Shortest Path Analysis
Calculated optimal routes between 15 major matatu hubs:
- CBD, Westlands, Rongai, Thika Road Mall, Kitengela
- Ruiru, Kayole, Eastleigh, Kibera, Karen
- Kasarani, Embakasi, Dandora, Buruburu, Ngong Road

**Output:** Travel times, distances, and optimal routes

### 2. Betweenness Centrality
Identified the most critical intersections in the network:
- Top 20 nodes ranked by importance
- Geographic distribution analysis
- Impact on traffic flow

**Key Result:** Kangundo Road dominates top critical nodes

### 3. Small-World Analysis
Analyzed network topology properties:
- Average path length: 25.6 hops
- Clustering coefficient: 0.0288
- Comparison to random networks
- Small-world coefficient: 818.88

**Key Result:** Exceptional small-world properties

### 4. Road Closure Simulation
Simulated closing top 10 critical nodes:
- Measured delays and disconnections
- Tested route resilience
- Identified vulnerable routes

**Key Result:** Network shows good resilience with alternatives

## 🗂️ Repository Structure

```
├── 01_download_data.py              # Download Nairobi road network
├── 02_define_hubs.py                # Define matatu hub locations
├── 03_add_weights.py                # Add travel time weights
├── 04_shortest_paths.py             # Shortest path analysis
├── 05_centrality_analysis.py        # Betweenness centrality
├── 06_small_world_analysis.py       # Small-world properties
├── 07_road_closure_simulation.py    # Impact simulation
├── 08_interactive_visualization.py  # Create interactive map
│
├── Data Files/
│   ├── nairobi_network.graphml          # Raw road network
│   ├── nairobi_network_weighted.graphml # Network with weights
│   ├── matatu_hubs.csv                  # Hub locations
│   ├── shortest_paths_analysis.csv      # Route data
│   ├── critical_intersections.csv       # Top critical nodes
│   ├── small_world_analysis.csv         # Network metrics
│   └── closure_simulation_results.csv   # Simulation results
│
├── Visualizations/
│   ├── shortest_paths_visualization.png      # Route comparisons
│   ├── centrality_network_map.png           # Critical nodes map
│   ├── centrality_distribution.png          # Statistical charts
│   ├── critical_nodes_geographic.png        # Geographic plot
│   ├── small_world_comparison.png           # Network metrics
│   ├── degree_distribution.png              # Connectivity chart
│   ├── closure_impact_analysis.png          # Impact visualization
│   ├── route_vulnerability_heatmap.png      # Vulnerability matrix
│   └── nairobi_matatu_network_interactive.html  # Interactive map
│
├── COMPREHENSIVE_ANALYSIS_REPORT.md  # Full analysis report
└── README.md                         # This file
```

## 🚀 Getting Started

### Prerequisites

```bash
Python 3.8+
pip install osmnx networkx matplotlib pandas geopandas folium
```

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/nairobi-matatu-network.git
cd nairobi-matatu-network
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

### Running the Analysis

Run scripts in order:

```bash
# 1. Download road network
python 01_download_data.py

# 2. Define matatu hubs
python 02_define_hubs.py

# 3. Add travel time weights
python 03_add_weights.py

# 4. Shortest path analysis
python 04_shortest_paths.py

# 5. Centrality analysis
python 05_centrality_analysis.py

# 6. Small-world analysis
python 06_small_world_analysis.py

# 7. Road closure simulation
python 07_road_closure_simulation.py

# 8. Create interactive visualization
python 08_interactive_visualization.py
```

## 📈 Results Summary

### Network Metrics
| Metric | Value |
|--------|-------|
| Nodes | 36,426 |
| Edges | 46,520 |
| Average Degree | 2.54 |
| Average Path Length | 25.60 hops |
| Clustering Coefficient | 0.0288 |
| Network Diameter | 81.64 hops |
| **Small-World σ** | **818.88** |

### Top Critical Intersections
| Rank | Location | Centrality |
|------|----------|------------|
| 1 | Komarock-Mwiki Road | 0.191887 |
| 2 | Kangundo Road | 0.188324 |
| 3 | Kangundo Road | 0.187173 |
| 4 | Kangundo Road | 0.178550 |
| 5 | Kangundo Road | 0.177777 |

## 💡 Key Recommendations

### Short-Term (0-2 years)
- ✅ Real-time monitoring of Kangundo Road corridor
- ✅ Traffic signal optimization at top 20 critical nodes
- ✅ Rapid incident response protocols
- ✅ Dynamic routing for matatus during disruptions

### Medium-Term (2-5 years)
- 🔨 Expand Kangundo Road capacity
- 🔨 Build parallel routes in eastern Nairobi
- 🔨 Add strategic shortcuts to reduce path lengths
- 🔨 Upgrade top critical intersections

### Long-Term (5-10 years)
- 🏗️ Develop orbital/ring roads
- 🏗️ Mass transit integration (BRT/rail)
- 🏗️ Preserve grid patterns in new developments
- 🏗️ Multi-nodal city structure development

## 🔬 Methodology

### Data Sources
- **OpenStreetMap** - Road network geometry and attributes
- **Manual Input** - Matatu hub locations
- **Network Analysis** - Python (NetworkX, OSMnx)

### Analysis Techniques
1. **Dijkstra's Algorithm** - Shortest paths
2. **Betweenness Centrality** - Critical node identification
3. **Small-World Metrics** - Network topology analysis
4. **Simulation** - Impact assessment

### Tools & Libraries
- **OSMnx** - OpenStreetMap network analysis
- **NetworkX** - Graph algorithms
- **Pandas** - Data manipulation
- **Matplotlib** - Visualization
- **Folium** - Interactive maps
- **GeoPandas** - Geospatial analysis

## 📚 Academic Context

This project applies network science principles to African urban transportation:
- Complex systems analysis
- Graph theory applications
- Transportation network optimization
- Urban planning insights

**Related Fields:**
- Network Science
- Transportation Engineering
- Urban Planning
- Data Science
- Geographic Information Systems (GIS)

## 🎓 Learning Outcomes

This project demonstrates:
- ✅ Applying graph theory to real-world problems
- ✅ Network analysis and centrality measures
- ✅ Small-world network properties
- ✅ Data visualization and interpretation
- ✅ Python programming for spatial analysis
- ✅ Critical infrastructure identification

## 📖 References

**Network Science:**
- Watts, D. J., & Strogatz, S. H. (1998). *Collective dynamics of 'small-world' networks*. Nature.
- Newman, M. E. J. (2003). *The structure and function of complex networks*. SIAM Review.

**Transportation Networks:**
- Derrible, S., & Kennedy, C. (2010). *The complexity and robustness of metro networks*. Physica A.
- Boeing, G. (2017). *OSMnx: New methods for acquiring, constructing, analyzing, and visualizing complex street networks*.

## 🤝 Contributing

Contributions are welcome! Areas for enhancement:
- Real-time traffic data integration
- Actual matatu GPS data analysis
- Temporal analysis (peak hours, seasons)
- Multimodal transport integration
- Demand modeling

## 📄 License

This project is open source and available under the MIT License.

## 👤 Author: Joan Waweru

**Network Analysis Project**
- Course: Social and Technological Networks
- Institution: University of Debrecen
- Year: 2025

## 🙏 Acknowledgments

- OpenStreetMap contributors for road network data
- OSMnx developers for the amazing toolkit
- NetworkX team for graph analysis tools
- Nairobi matatu operators for inspiration

## 📧 Contact

For questions or collaboration:
- Email: joanwaweru.tech@gmail.com
- GitHub: [@JoanWaweru]
- LinkedIn: [JoanWaweru]

---

**⭐ If you find this project useful, please give it a star!**

---

### 🗺️ Interactive Map

Open `nairobi_matatu_network_interactive.html` in your browser to explore:
- Road network visualization
- Matatu hub locations
- Critical intersection highlights
- Sample shortest path routes
- Clickable markers with detailed info

![Interactive Map Preview](critical_nodes_geographic.png)

---

**Built with ❤️ for better urban transportation in Nairobi**