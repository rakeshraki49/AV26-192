"""
Demo script for 3D Street Visualization
Generates sample visualizations and saves them as HTML files.
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from utils.street_3d_visualizer import Street3DVisualizer
from utils.data_generator import generate_intersection_data
import pandas as pd

def main():
    """Generate demo 3D visualizations."""
    
    print("🏙️  PedSafe AI - 3D Street Visualizer Demo")
    print("=" * 60)
    
    # Load data
    print("📊 Loading intersection data...")
    df = generate_intersection_data()
    
    # Initialize visualizer
    print("🎨 Initializing 3D visualizer...")
    visualizer = Street3DVisualizer()
    
    # Select some interesting streets
    demo_streets = [
        "Silk Board Junction",
        "KR Puram Signal", 
        "Marathahalli Bridge",
        "MG Road Brigade Junction",
        "Richmond Circle"
    ]
    
    print(f"\n🎬 Generating visualizations for {len(demo_streets)} streets...")
    print("-" * 60)
    
    # Create output directory
    output_dir = "3d_visualizations_output"
    os.makedirs(output_dir, exist_ok=True)
    
    for street_name in demo_streets:
        print(f"\n📍 Processing: {street_name}")
        
        # Get street data
        row = df[df['name'] == street_name].iloc[0]
        
        # Generate before visualization
        print("   ⚠️  Creating 'before' scene...")
        before_fig = visualizer.create_complete_scene(row, redesigned=False)
        before_file = os.path.join(output_dir, f"{street_name.replace(' ', '_')}_before.html")
        before_fig.write_html(before_file)
        print(f"   ✅ Saved: {before_file}")
        
        # Generate after visualization
        print("   ✨ Creating 'after' scene...")
        after_fig = visualizer.create_complete_scene(row, redesigned=True)
        after_file = os.path.join(output_dir, f"{street_name.replace(' ', '_')}_after.html")
        after_fig.write_html(after_file)
        print(f"   ✅ Saved: {after_file}")
        
        # Get statistics
        before_stats = visualizer.get_stats_data(row, redesigned=False)
        after_stats = visualizer.get_stats_data(row, redesigned=True)
        
        print(f"\n   📊 Statistics:")
        print(f"      Safety:        {before_stats['danger_score']:.1f} → {after_stats['danger_score']:.1f} (+{after_stats['danger_score'] - before_stats['danger_score']:.1f})")
        print(f"      Accessibility: {before_stats['accessibility']:.1f} → {after_stats['accessibility']:.1f} (+{after_stats['accessibility'] - before_stats['accessibility']:.1f})")
        print(f"      Sustainability: {before_stats['sustainability']:.1f} → {after_stats['sustainability']:.1f} (+{after_stats['sustainability'] - before_stats['sustainability']:.1f})")
        print(f"      Est. Cost:     {after_stats['cost']}")
    
    print("\n" + "=" * 60)
    print(f"✅ Demo complete! Generated {len(demo_streets) * 2} visualizations")
    print(f"📁 Output directory: {output_dir}/")
    print("\n💡 Open the HTML files in your browser to view the 3D scenes!")
    print("   You can rotate, zoom, and pan each visualization.")
    
    # Generate summary report
    print("\n📝 Generating summary report...")
    summary_file = os.path.join(output_dir, "summary_report.txt")
    
    with open(summary_file, 'w') as f:
        f.write("PedSafe AI - 3D Street Visualization Demo Report\n")
        f.write("=" * 60 + "\n\n")
        
        for street_name in demo_streets:
            row = df[df['name'] == street_name].iloc[0]
            before_stats = visualizer.get_stats_data(row, redesigned=False)
            after_stats = visualizer.get_stats_data(row, redesigned=True)
            
            f.write(f"Street: {street_name}\n")
            f.write(f"Zone: {row['zone']}\n")
            f.write(f"Current Width: {row['road_width']}m\n")
            f.write(f"Current Lanes: {row['num_lanes']}\n")
            f.write(f"\nBefore Optimization:\n")
            f.write(f"  - Safety Score: {before_stats['danger_score']}/100\n")
            f.write(f"  - Accessibility: {before_stats['accessibility']}/100\n")
            f.write(f"  - Sustainability: {before_stats['sustainability']}/100\n")
            f.write(f"  - Walkability: {before_stats['walkability']}/100\n")
            f.write(f"\nAfter Optimization:\n")
            f.write(f"  - Safety Score: {after_stats['danger_score']}/100 (+{after_stats['danger_score'] - before_stats['danger_score']:.1f})\n")
            f.write(f"  - Accessibility: {after_stats['accessibility']}/100 (+{after_stats['accessibility'] - before_stats['accessibility']:.1f})\n")
            f.write(f"  - Sustainability: {after_stats['sustainability']}/100 (+{after_stats['sustainability'] - before_stats['sustainability']:.1f})\n")
            f.write(f"  - Walkability: {after_stats['walkability']}/100 (+{after_stats['walkability'] - before_stats['walkability']:.1f})\n")
            f.write(f"  - Estimated Cost: {after_stats['cost']}\n")
            f.write("\n" + "-" * 60 + "\n\n")
        
        f.write("\nKey Improvements Across All Streets:\n")
        f.write("- Minimum 2.5m wide footpaths (IRC:103 compliant)\n")
        f.write("- Protected 2.0m cycling lanes\n")
        f.write("- Multi-utility zones with greenery\n")
        f.write("- Universal accessibility features\n")
        f.write("- Traffic calming measures\n")
        f.write("- Solar-powered street lighting\n")
        f.write("\nEnvironmental Impact:\n")
        f.write("- Urban heat island reduction: 3-5°C\n")
        f.write("- CO₂ absorption from street trees\n")
        f.write("- Improved air quality\n")
        f.write("- Stormwater management\n")
    
    print(f"✅ Summary report saved: {summary_file}")
    
    print("\n" + "=" * 60)
    print("🎉 Demo completed successfully!")
    print("\n📖 Next steps:")
    print("   1. Open the HTML files in your browser")
    print("   2. Explore the 3D scenes with mouse controls")
    print("   3. Compare before/after transformations")
    print("   4. Run the full app: streamlit run app.py")
    print("   5. Or run: python run_3d_visualizer.py")
    print("\n🌟 Transform dangerous streets into safe spaces!")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        print("\n💡 Make sure all dependencies are installed:")
        print("   pip install -r requirements.txt")
