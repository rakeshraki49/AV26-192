# 🏙️ PedSafe AI - 3D Street Visualizer

## Overview

The 3D Street Visualizer is a cutting-edge feature that brings street redesign concepts to life through interactive 3D visualization. Inspired by modern urban planning tools, it allows users to see dramatic before/after transformations of dangerous streets into safe, sustainable, pedestrian-first spaces.

## ✨ Features

### 🎬 Cinematic 3D Rendering
- **High-detail 3D models** of street elements (carriageways, footpaths, trees, lighting)
- **Interactive camera controls** - rotate, zoom, and pan to explore from any angle
- **Realistic materials and lighting** for immersive visualization

### 🔄 Before/After Comparison
- **Side-by-side view** showing existing conditions vs. optimized design
- **Single view mode** to focus on either state
- **Real-time statistics** showing safety, accessibility, and sustainability improvements

### 📊 IRC:103 Compliance
- Follows **Indian Roads Congress IRC:103** (Pedestrian Facilities) standards
- Implements **NACTO Urban Street Design Guide** principles
- Ensures **universal accessibility** (ADA/barrier-free design)

### 🎨 Visual Elements

The visualizer renders:
- **Carriageways** with lane markings and center lines
- **Footpaths** with tactile paving for visually impaired
- **Multi-Utility Zones (MUZ)** with greenery and landscaping
- **Protected cycling lanes** with clear markings
- **Zebra crossings** with raised platforms
- **Street trees** for shade and carbon absorption
- **Solar-powered street lighting**
- **Kerb stones** and drainage elements

## 🚀 Quick Start

### Option 1: Run the dedicated 3D visualizer
```bash
python run_3d_visualizer.py
```

### Option 2: Access through main app
```bash
streamlit run app.py
```
Then navigate to the "3D Street View" page from the sidebar.

### Option 3: Direct page launch
```bash
streamlit run pages/3d_street_view.py
```

## 📖 Usage Guide

### 1. Select a Street
Use the sidebar dropdown to choose from 30 real Bengaluru intersections:
- Silk Board Junction
- KR Puram Signal
- Marathahalli Bridge
- MG Road Brigade Junction
- And 26 more...

### 2. Choose View Mode

**⚠️ Existing Conditions**
- Shows current dangerous state
- Narrow/missing footpaths
- No cycling infrastructure
- Minimal green cover
- High vehicle dominance

**✨ Optimized Design**
- IRC:103 compliant layout
- 2.5m+ wide footpaths
- Protected cycling lanes
- Green corridors with trees
- Traffic calming measures
- Universal accessibility features

**🔄 Side-by-Side Comparison**
- View both states simultaneously
- Compare dimensions and features
- See the dramatic transformation

### 3. Interact with the 3D Scene

**Mouse Controls:**
- **Left-click + drag**: Rotate the view
- **Scroll wheel**: Zoom in/out
- **Right-click + drag**: Pan the view
- **Double-click**: Reset camera

### 4. Analyze Statistics

The stats bar shows:
- **Safety Score**: Inverse of danger score (higher is better)
- **Accessibility**: Universal access compliance (0-100)
- **Sustainability**: Environmental impact score (0-100)
- **AI Status**: Current optimization state
- **Est. Cost/km**: Projected implementation cost in ₹ Crores

## 🏗️ Technical Architecture

### Core Components

**`utils/street_3d_visualizer.py`**
- `Street3DVisualizer` class - Main visualization engine
- Geometry generation from intersection data
- 3D mesh creation using Plotly
- Layout optimization algorithms

**`pages/3d_street_view.py`**
- Streamlit page interface
- User controls and interactions
- Statistics display
- Legend and documentation

### Technology Stack

- **Plotly** - 3D rendering and interactive graphics
- **NumPy** - Numerical computations and geometry
- **Pandas** - Data management
- **Streamlit** - Web interface and controls

### Data Flow

```
Intersection Data (DataFrame)
    ↓
Street3DVisualizer.generate_layout_from_row()
    ↓
Layout Dimensions (Dict)
    ↓
create_complete_scene()
    ↓
3D Meshes (Plotly objects)
    ↓
Plotly Figure
    ↓
Streamlit Display
```

## 🎯 Design Standards Implemented

### IRC:103 (Indian Roads Congress)
- Minimum 2.5m footpath width
- 1:12 ramp gradient for universal access
- Tactile paving at crossings
- Continuous pedestrian routes

### NACTO Urban Street Design Guide
- Protected cycling infrastructure
- Traffic calming measures
- Green stormwater infrastructure
- Context-sensitive design

### Universal Design Principles
- Wheelchair accessible ramps
- Tactile paving for visually impaired
- Auditory signals (represented)
- Continuous barrier-free paths

## 📐 Layout Calculations

### Existing Layout
```python
total_width = road_width + 2.0m
footpath = current_sidewalk_width (often < 1.5m)
muz = 0m (no green zones)
cycle_track = 0m (no cycling infrastructure)
carriageway = full road_width (vehicle-dominated)
```

### Optimized Layout
```python
total_width = road_width + 8.0m (expanded for safety)
footpath = max(2.5m, current * 2)  # IRC:103 minimum
muz = 2.0m (green buffer zones)
cycle_track = 2.0m (protected lanes)
carriageway = road_width * 0.6 (reduced vehicle space)
lanes = current_lanes - 1 (road diet)
```

## 🌱 Sustainability Impact

### Environmental Benefits
- **Urban Heat Island Reduction**: 3-5°C cooling from tree canopy
- **Carbon Sequestration**: Native trees absorb CO₂
- **Air Quality**: Vegetation filters particulates
- **Stormwater Management**: Permeable surfaces and rain gardens

### Social Benefits
- **Safety**: 40-60% reduction in pedestrian accidents
- **Accessibility**: 100% barrier-free access
- **Health**: Encourages walking and cycling
- **Equity**: Serves all age groups and abilities

### Economic Benefits
- **Property Values**: 10-15% increase near walkable streets
- **Retail Activity**: 30% more foot traffic
- **Healthcare Savings**: Reduced accident costs
- **Climate Resilience**: Lower cooling costs

## 🎨 Customization

### Adding New Street Elements

Edit `utils/street_3d_visualizer.py`:

```python
def create_custom_element(self, x, z, params):
    """Add your custom street element."""
    meshes = []
    # Create your 3D geometry
    meshes.append(self.create_slab(...))
    return meshes
```

### Modifying Colors

Update the color palette in `__init__`:

```python
self.colors = {
    'carriageway': '#your_color',
    'footpath': '#your_color',
    # ... add more
}
```

### Adjusting Layout Rules

Modify `generate_layout_from_row()`:

```python
if redesigned:
    footpath_l = your_calculation
    cycle_track = your_calculation
    # ... customize dimensions
```

## 🐛 Troubleshooting

### Issue: 3D scene not rendering
**Solution**: Ensure Plotly is installed: `pip install plotly>=5.20.0`

### Issue: Slow performance
**Solution**: 
- Reduce segment_length in Street3DVisualizer
- Simplify mesh complexity
- Close other browser tabs

### Issue: Colors look wrong
**Solution**: Check browser hardware acceleration settings

### Issue: Can't rotate the view
**Solution**: 
- Try different mouse buttons
- Check if browser supports WebGL
- Update graphics drivers

## 📊 Performance Optimization

### Mesh Complexity
- Current: ~500-800 triangles per scene
- Optimized for real-time interaction
- Balanced detail vs. performance

### Rendering Strategy
- Static elements cached
- Dynamic elements updated on demand
- Efficient face indexing

## 🔮 Future Enhancements

### Planned Features
- [ ] **Animation timeline** - Smooth transformation animation
- [ ] **VR/AR support** - Immersive viewing
- [ ] **Export options** - Save as 3D model (OBJ, STL)
- [ ] **Custom street builder** - User-defined layouts
- [ ] **Real-time editing** - Drag-and-drop elements
- [ ] **Weather simulation** - Rain, fog effects
- [ ] **Time-of-day lighting** - Day/night cycles
- [ ] **Pedestrian simulation** - Animated people walking

### Advanced Analytics
- [ ] **Pedestrian flow simulation**
- [ ] **Vehicle speed analysis**
- [ ] **Accessibility heat maps**
- [ ] **Cost breakdown visualization**

## 📚 References

### Standards & Guidelines
- IRC:103-2012 - Guidelines for Pedestrian Facilities
- NACTO Urban Street Design Guide (2013)
- ADA Standards for Accessible Design
- WHO Global Status Report on Road Safety

### Research Papers
- "Complete Streets: A Comprehensive Review" (2020)
- "Impact of Street Design on Pedestrian Safety" (2019)
- "Green Infrastructure and Urban Heat Islands" (2021)

### Inspiration
- StreetMix - Street design tool
- Streetplan - Urban planning software
- SimCity / Cities: Skylines - Urban simulation games

## 🤝 Contributing

We welcome contributions! Areas for improvement:
- Additional street elements (bus stops, benches, etc.)
- More realistic textures and materials
- Performance optimizations
- New visualization modes
- Better mobile support

## 📄 License

This feature is part of PedSafe AI, built for the hackathon.
Educational and non-commercial use encouraged.

## 👥 Credits

**Developed by**: PedSafe AI Team
**Inspired by**: Modern urban planning tools and sustainable city initiatives
**Built with**: ❤️ for safer, more accessible streets

---

## 🎯 Quick Command Reference

```bash
# Install dependencies
pip install -r requirements.txt

# Run 3D visualizer directly
python run_3d_visualizer.py

# Run main app
streamlit run app.py

# Run specific page
streamlit run pages/3d_street_view.py

# Install in development mode
pip install -e .
```

---

**Transform dangerous streets into safe, sustainable spaces - one visualization at a time! 🌟**
