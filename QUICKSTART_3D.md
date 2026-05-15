# 🚀 Quick Start Guide - 3D Street Visualizer

## ⚡ 5-Minute Setup

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Run the Visualizer

**Option A: Direct Launch (Recommended)**
```bash
python run_3d_visualizer.py
```

**Option B: Through Main App**
```bash
streamlit run app.py
# Then click "3D Street View" in the sidebar
```

**Option C: Generate Demo Files**
```bash
python demo_3d_visualization.py
# Creates HTML files you can open in any browser
```

### Step 3: Explore!

1. **Select a street** from the dropdown (try "Silk Board Junction")
2. **Choose view mode**: Existing → Optimized → Comparison
3. **Interact with 3D scene**:
   - 🖱️ Left-click + drag to rotate
   - 🔍 Scroll to zoom
   - 👆 Right-click + drag to pan

## 🎯 What You'll See

### Existing Conditions (Before)
- ⚠️ Narrow or missing footpaths
- 🚗 Vehicle-dominated space
- ❌ No cycling infrastructure
- 🌑 Minimal green cover

### Optimized Design (After)
- ✅ 2.5m+ wide footpaths
- 🚴 Protected cycling lanes
- 🌳 Green corridors with trees
- ♿ Universal accessibility
- 💡 Solar street lighting

## 📊 Understanding the Stats

| Metric | What It Means | Good Score |
|--------|---------------|------------|
| **Safety Score** | Inverse of danger (higher = safer) | > 70 |
| **Accessibility** | Universal access compliance | > 80 |
| **Sustainability** | Environmental impact | > 75 |
| **Walkability** | Overall pedestrian-friendliness | > 70 |

## 🎨 Color Legend

- **Dark Gray** (#1c1c24) - Carriageway (road surface)
- **Beige** (#c8b89a) - Footpath
- **Green** (#16a34a) - Multi-utility zone / Greenery
- **Blue** (#1e40af) - Cycle track
- **Yellow** (#facc15) - Center line
- **White** (#f8fafc) - Crosswalk stripes

## 💡 Pro Tips

### Get the Best View
1. Start with "Side-by-Side Comparison" mode
2. Zoom in to see details (tactile paving, lane markings)
3. Rotate to see the full street length

### Compare Effectively
1. Look at footpath width difference
2. Notice the new green zones
3. Count the trees added
4. See the protected cycle lanes

### Understand the Impact
- **Before**: Dangerous, car-centric, inaccessible
- **After**: Safe, people-first, sustainable

## 🏙️ Try These Streets

**Most Dramatic Transformations:**
1. **Silk Board Junction** - Major improvement in safety
2. **KR Puram Signal** - Excellent green corridor addition
3. **Marathahalli Bridge** - Great cycling infrastructure

**High-Risk Areas:**
- Look for streets with danger score > 7.0
- These show the biggest improvements

## 🐛 Troubleshooting

### Scene Not Loading?
```bash
# Reinstall Plotly
pip install --upgrade plotly>=5.20.0
```

### Slow Performance?
- Close other browser tabs
- Try a different browser (Chrome recommended)
- Reduce window size

### Can't Rotate View?
- Make sure you're clicking inside the 3D scene
- Try different mouse buttons
- Check if WebGL is enabled in your browser

## 📱 Browser Compatibility

| Browser | Support | Notes |
|---------|---------|-------|
| Chrome | ✅ Excellent | Recommended |
| Firefox | ✅ Good | Works well |
| Safari | ✅ Good | May be slower |
| Edge | ✅ Good | Chromium-based |

## 🎓 Next Steps

### Learn More
- Read `3D_VISUALIZER_README.md` for detailed documentation
- Check `IMPLEMENTATION_GUIDE.md` for technical details

### Customize
- Edit `utils/street_3d_visualizer.py` to add elements
- Modify colors in the `__init__` method
- Adjust layout rules in `generate_layout_from_row()`

### Contribute
- Add new street elements (benches, bus stops, etc.)
- Improve performance
- Create better textures
- Add animation features

## 🆘 Need Help?

### Common Questions

**Q: How do I save a visualization?**
A: Run `python demo_3d_visualization.py` to generate HTML files

**Q: Can I use my own street data?**
A: Yes! Add your data to the DataFrame in `utils/data_generator.py`

**Q: How accurate are the dimensions?**
A: Based on IRC:103 standards and real Bengaluru measurements

**Q: Can I export to CAD?**
A: Not yet, but it's on the roadmap!

### Get Support

- 📖 Read the full documentation
- 🐛 Check the troubleshooting section
- 💬 Ask the development team

## 🎉 Success Checklist

- [ ] Installed dependencies
- [ ] Launched the visualizer
- [ ] Selected a street
- [ ] Viewed existing conditions
- [ ] Viewed optimized design
- [ ] Compared side-by-side
- [ ] Rotated and zoomed the 3D scene
- [ ] Read the statistics
- [ ] Understood the improvements

## 🌟 Share Your Experience

Transformed a dangerous street into a safe space? Share it!

- Take screenshots of before/after
- Note the improvement statistics
- Share with urban planners
- Advocate for real-world implementation

---

## 🚦 Quick Command Reference

```bash
# Install
pip install -r requirements.txt

# Run visualizer
python run_3d_visualizer.py

# Generate demos
python demo_3d_visualization.py

# Run main app
streamlit run app.py

# Run specific page
streamlit run pages/3d_street_view.py
```

---

**Ready to transform streets? Let's go! 🚀**

*Built for safer, more accessible cities. One street at a time.* 🌆
