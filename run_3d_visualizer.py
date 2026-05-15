"""
Quick launcher for the 3D Street Visualizer
Run this file to directly open the 3D visualization page.
"""

import subprocess
import sys
import os

def main():
    """Launch the 3D Street Visualizer page."""
    
    # Get the path to the 3D visualizer page
    page_path = os.path.join(os.path.dirname(__file__), 'pages', '3d_street_view.py')
    
    print("🏙️  Launching PedSafe AI - 3D Street Visualizer...")
    print("=" * 60)
    print("📍 Opening 3D visualization interface...")
    print("🌐 The app will open in your default browser")
    print("=" * 60)
    
    # Run streamlit with the specific page
    try:
        subprocess.run([
            sys.executable, '-m', 'streamlit', 'run',
            page_path,
            '--server.port=8501',
            '--server.headless=false'
        ])
    except KeyboardInterrupt:
        print("\n\n✅ 3D Visualizer closed successfully!")
    except Exception as e:
        print(f"\n❌ Error launching visualizer: {e}")
        print("\nTry running manually with:")
        print(f"  streamlit run {page_path}")

if __name__ == "__main__":
    main()
