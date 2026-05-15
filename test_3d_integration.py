"""
Quick test to verify 3D visualizer integration
"""

import sys
sys.path.insert(0, '.')

print("🧪 Testing 3D Visualizer Integration...")
print("=" * 60)

# Test 1: Import visualizer
print("\n1. Testing import...")
try:
    from utils.street_3d_visualizer import Street3DVisualizer
    print("   ✅ Street3DVisualizer imported successfully")
except Exception as e:
    print(f"   ❌ Import failed: {e}")
    sys.exit(1)

# Test 2: Import data generator
print("\n2. Testing data generator...")
try:
    from utils.data_generator import generate_intersection_data
    print("   ✅ Data generator imported successfully")
except Exception as e:
    print(f"   ❌ Import failed: {e}")
    sys.exit(1)

# Test 3: Generate data
print("\n3. Generating test data...")
try:
    df = generate_intersection_data()
    print(f"   ✅ Generated {len(df)} intersections")
except Exception as e:
    print(f"   ❌ Data generation failed: {e}")
    sys.exit(1)

# Test 4: Initialize visualizer
print("\n4. Initializing visualizer...")
try:
    visualizer = Street3DVisualizer()
    print("   ✅ Visualizer initialized")
except Exception as e:
    print(f"   ❌ Initialization failed: {e}")
    sys.exit(1)

# Test 5: Generate layout
print("\n5. Testing layout generation...")
try:
    row = df.iloc[0]
    layout_before = visualizer.generate_layout_from_row(row, redesigned=False)
    layout_after = visualizer.generate_layout_from_row(row, redesigned=True)
    print(f"   ✅ Before layout: {layout_before['totalWidth']:.1f}m wide")
    print(f"   ✅ After layout: {layout_after['totalWidth']:.1f}m wide")
except Exception as e:
    print(f"   ❌ Layout generation failed: {e}")
    sys.exit(1)

# Test 6: Create 3D scene
print("\n6. Testing 3D scene creation...")
try:
    fig = visualizer.create_complete_scene(row, redesigned=False)
    print(f"   ✅ Scene created with {len(fig.data)} mesh objects")
except Exception as e:
    print(f"   ❌ Scene creation failed: {e}")
    sys.exit(1)

# Test 7: Get statistics
print("\n7. Testing statistics calculation...")
try:
    stats = visualizer.get_stats_data(row, redesigned=True)
    print(f"   ✅ Safety: {stats['danger_score']}/100")
    print(f"   ✅ Accessibility: {stats['accessibility']}/100")
    print(f"   ✅ Sustainability: {stats['sustainability']}/100")
except Exception as e:
    print(f"   ❌ Statistics calculation failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ All tests passed! 3D Visualizer is ready to use!")
print("\n🚀 To run the app:")
print("   streamlit run app.py")
print("\n💡 Then select '🏙️ 3D Street Visualizer' from the sidebar")
