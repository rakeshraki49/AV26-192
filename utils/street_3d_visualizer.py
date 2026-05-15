"""
PedSafe AI — 3D Street Scene Visualizer
Generates interactive 3D street visualizations showing before/after redesign transformations.
Similar to StreetScene3D.jsx but implemented in Python using Plotly.
Includes animated vehicles, pedestrians, and cyclists.
"""

import plotly.graph_objects as go
import numpy as np
from typing import Dict, List, Tuple, Optional
import pandas as pd
import time


class Street3DVisualizer:
    """
    Creates cinematic 3D street visualizations with animated transformations
    from existing dangerous conditions to IRC:103 optimized layouts.
    """
    
    def __init__(self):
        self.segment_length = 50  # meters
        self.y_ground = 0
        
        # Color palette matching the React component
        self.colors = {
            'carriageway': '#1c1c24',
            'center_line': '#facc15',
            'lane_marking': '#e2e8f0',
            'footpath': '#c8b89a',
            'footpath_accent': '#eab308',
            'green_muz': '#16a34a',
            'green_accent': '#22c55e',
            'cycle_track': '#1e40af',
            'cycle_marking': '#3b82f6',
            'crosswalk': '#f8fafc',
            'tree_trunk': '#713f12',
            'tree_foliage': '#15803d',
            'tree_top': '#16a34a',
            'streetlight_pole': '#475569',
            'streetlight_lamp': '#fef9c3',
            'kerb': '#374151',
            'ground': '#0f172a',
        }
        
        # Car colors for variety
        self.car_colors = ['#dc2626', '#1d4ed8', '#15803d', '#d97706', '#7c3aed', '#0891b2']
    
    def generate_layout_from_row(self, row: pd.Series, redesigned: bool = False) -> Dict:
        """
        Generate street layout dimensions from intersection data.
        
        Args:
            row: DataFrame row with intersection data
            redesigned: If True, apply IRC:103 optimized dimensions
        
        Returns:
            Dictionary with layout dimensions
        """
        if redesigned:
            # Optimized layout following IRC:103 and NACTO guidelines
            total_width = row.get('road_width', 14.0) + 8.0  # Add space for improvements
            footpath_l = max(2.5, row.get('sidewalk_width', 1.2) * 2)
            footpath_r = footpath_l
            muz_l = 2.0  # Multi-utility zone with greenery
            muz_r = 2.0
            cycle_track = 2.0  # Protected cycling lane
            carriageway = max(7.0, row.get('road_width', 14.0) * 0.6)  # Reduced vehicle space
            lanes = max(2, int(row.get('num_lanes', 4)) - 1)
        else:
            # Existing dangerous conditions
            total_width = row.get('road_width', 14.0) + 2.0
            footpath_l = row.get('sidewalk_width', 1.2)
            footpath_r = footpath_l
            muz_l = 0.0
            muz_r = 0.0
            cycle_track = 0.0
            carriageway = row.get('road_width', 14.0)
            lanes = int(row.get('num_lanes', 4))
        
        return {
            'totalWidth': total_width,
            'footpathL': footpath_l,
            'footpathR': footpath_r,
            'muzL': muz_l,
            'muzR': muz_r,
            'cycleTrack': cycle_track,
            'carriageway': carriageway,
            'lanes': lanes,
        }
    
    def create_slab(self, x: float, z: float, width: float, depth: float, 
                    height: float, color: str, name: str = "") -> go.Mesh3d:
        """Create a 3D box (slab) for street elements."""
        # Box vertices
        x_coords = [x - width/2, x + width/2]
        y_coords = [self.y_ground, self.y_ground + height]
        z_coords = [z - depth/2, z + depth/2]
        
        # Create all 8 vertices of the box
        vertices = []
        for xi in x_coords:
            for yi in y_coords:
                for zi in z_coords:
                    vertices.append([xi, yi, zi])
        
        vertices = np.array(vertices)
        
        # Define the 12 triangular faces of the box
        faces = [
            [0, 1, 3], [0, 3, 2],  # Front
            [4, 6, 7], [4, 7, 5],  # Back
            [0, 2, 6], [0, 6, 4],  # Left
            [1, 5, 7], [1, 7, 3],  # Right
            [0, 4, 5], [0, 5, 1],  # Bottom
            [2, 3, 7], [2, 7, 6],  # Top
        ]
        
        i, j, k = zip(*faces)
        
        return go.Mesh3d(
            x=vertices[:, 0],
            y=vertices[:, 1],
            z=vertices[:, 2],
            i=list(i), j=list(j), k=list(k),
            color=color,
            opacity=1.0,
            name=name,
            hoverinfo='name',
            lighting=dict(ambient=0.5, diffuse=0.8, specular=0.3, roughness=0.8),
            flatshading=False,
        )
    
    def create_carriageway(self, layout: Dict) -> List[go.Mesh3d]:
        """Create the main road carriageway with lane markings."""
        meshes = []
        half = layout['totalWidth'] / 2
        road_x = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] + layout['carriageway'] / 2
        
        # Main road surface
        meshes.append(self.create_slab(
            road_x, 0, layout['carriageway'], self.segment_length, 
            0.04, self.colors['carriageway'], 'Carriageway'
        ))
        
        # Center line
        meshes.append(self.create_slab(
            road_x, 0, 0.12, self.segment_length,
            0.05, self.colors['center_line'], 'Center Line'
        ))
        
        # Dashed lane markings
        for z in range(-int(self.segment_length/2) + 3, int(self.segment_length/2), 5):
            # Left lane marking
            meshes.append(self.create_slab(
                road_x - layout['carriageway'] * 0.25, z, 0.08, 2.5,
                0.01, self.colors['lane_marking'], 'Lane Marking'
            ))
            # Right lane marking
            meshes.append(self.create_slab(
                road_x + layout['carriageway'] * 0.25, z, 0.08, 2.5,
                0.01, self.colors['lane_marking'], 'Lane Marking'
            ))
        
        return meshes
    
    def create_footpath(self, cx: float, width: float) -> List[go.Mesh3d]:
        """Create footpath with tactile paving."""
        if width < 0.3:
            return []
        
        meshes = []
        # Main footpath surface
        meshes.append(self.create_slab(
            cx, 0, width, self.segment_length,
            0.08, self.colors['footpath'], 'Footpath'
        ))
        
        # Tactile paving strip
        if width > 0.5:
            meshes.append(self.create_slab(
                cx, 0, min(0.4, width * 0.2), self.segment_length,
                0.09, self.colors['footpath_accent'], 'Tactile Paving'
            ))
        
        return meshes
    
    def create_green_muz(self, cx: float, width: float) -> List[go.Mesh3d]:
        """Create multi-utility zone with greenery."""
        if width < 0.3:
            return []
        
        meshes = []
        # Green base
        meshes.append(self.create_slab(
            cx, 0, width, self.segment_length,
            0.07, self.colors['green_muz'], 'Green Zone'
        ))
        
        # Grass accent
        meshes.append(self.create_slab(
            cx, 0, width, self.segment_length,
            0.08, self.colors['green_accent'], 'Grass'
        ))
        
        return meshes
    
    def create_cycle_track(self, cx: float, width: float) -> List[go.Mesh3d]:
        """Create protected cycling lane."""
        if width < 0.5:
            return []
        
        meshes = []
        # Cycle track base
        meshes.append(self.create_slab(
            cx, 0, width, self.segment_length,
            0.06, self.colors['cycle_track'], 'Cycle Track'
        ))
        
        # Cycle lane markings
        for z in [-15, -5, 5, 15]:
            meshes.append(self.create_slab(
                cx, z, width * 0.5, 1.2,
                0.07, self.colors['cycle_marking'], 'Cycle Marking'
            ))
        
        return meshes
    
    def create_tree(self, x: float, z: float, scale: float = 1.0) -> List[go.Mesh3d]:
        """Create a tree with trunk and foliage."""
        meshes = []
        
        # Trunk (cylinder approximation using mesh)
        trunk_height = 1.6 * scale
        trunk_radius = 0.12 * scale
        
        # Create trunk vertices (simplified cylinder)
        n_sides = 8
        angles = np.linspace(0, 2*np.pi, n_sides, endpoint=False)
        
        trunk_verts = []
        for y in [self.y_ground + 0.8*scale, self.y_ground + 0.8*scale + trunk_height]:
            for angle in angles:
                trunk_verts.append([
                    x + trunk_radius * np.cos(angle),
                    y,
                    z + trunk_radius * np.sin(angle)
                ])
        
        trunk_verts = np.array(trunk_verts)
        
        # Create trunk faces
        trunk_faces = []
        for i in range(n_sides):
            next_i = (i + 1) % n_sides
            # Side faces
            trunk_faces.extend([
                [i, next_i, n_sides + i],
                [next_i, n_sides + next_i, n_sides + i]
            ])
        
        i_t, j_t, k_t = zip(*trunk_faces)
        
        meshes.append(go.Mesh3d(
            x=trunk_verts[:, 0], y=trunk_verts[:, 1], z=trunk_verts[:, 2],
            i=list(i_t), j=list(j_t), k=list(k_t),
            color=self.colors['tree_trunk'],
            name='Tree Trunk',
            hoverinfo='name',
        ))
        
        # Foliage spheres (approximated)
        # Lower foliage
        meshes.append(self._create_sphere(
            x, self.y_ground + 2.0*scale, z, 0.9*scale, 
            self.colors['tree_foliage'], 'Tree Foliage'
        ))
        
        # Upper foliage
        meshes.append(self._create_sphere(
            x, self.y_ground + 2.7*scale, z, 0.6*scale,
            self.colors['tree_top'], 'Tree Top'
        ))
        
        return meshes
    
    def _create_sphere(self, x: float, y: float, z: float, radius: float, 
                       color: str, name: str) -> go.Mesh3d:
        """Create a sphere mesh."""
        # Create sphere using spherical coordinates
        u = np.linspace(0, 2 * np.pi, 15)
        v = np.linspace(0, np.pi, 10)
        
        sphere_x = x + radius * np.outer(np.cos(u), np.sin(v)).flatten()
        sphere_y = y + radius * np.outer(np.ones(np.size(u)), np.cos(v)).flatten()
        sphere_z = z + radius * np.outer(np.sin(u), np.sin(v)).flatten()
        
        # Create faces for the sphere
        faces = []
        n_u, n_v = len(u), len(v)
        for i in range(n_u - 1):
            for j in range(n_v - 1):
                idx = i * n_v + j
                faces.append([idx, idx + 1, idx + n_v])
                faces.append([idx + 1, idx + n_v + 1, idx + n_v])
        
        i_s, j_s, k_s = zip(*faces) if faces else ([], [], [])
        
        return go.Mesh3d(
            x=sphere_x, y=sphere_y, z=sphere_z,
            i=list(i_s), j=list(j_s), k=list(k_s),
            color=color,
            name=name,
            hoverinfo='name',
        )
    
    def create_streetlight(self, x: float, z: float) -> List[go.Mesh3d]:
        """Create a streetlight pole with lamp."""
        meshes = []
        
        # Pole
        meshes.append(self.create_slab(
            x, z, 0.08, 0.08, 6.0,
            self.colors['streetlight_pole'], 'Streetlight Pole'
        ))
        
        # Lamp head
        meshes.append(self.create_slab(
            x + 0.4, z, 0.8, 0.35, 0.12,
            self.colors['streetlight_lamp'], 'Streetlight Lamp'
        ))
        
        return meshes
    
    def create_crosswalk(self, road_x: float, width: float) -> List[go.Mesh3d]:
        """Create zebra crossing stripes."""
        meshes = []
        stripes = 6
        stripe_w = width / (stripes * 2 - 1)
        
        for i in range(stripes):
            x_pos = road_x - width/2 + stripe_w * (2*i + 0.5)
            meshes.append(self.create_slab(
                x_pos, 0, stripe_w, 3.5, 0.05,
                self.colors['crosswalk'], 'Crosswalk'
            ))
        
        return meshes
    
    def create_vehicle(self, x: float, z: float, color_idx: int = 0) -> List[go.Mesh3d]:
        """Create a simple vehicle (car) mesh."""
        meshes = []
        car_color = self.car_colors[color_idx % len(self.car_colors)]
        
        # Car body
        meshes.append(self.create_slab(
            x, z, 0.9, 1.8, 0.45,
            car_color, 'Vehicle'
        ))
        
        # Car cabin
        meshes.append(self.create_slab(
            x, z, 0.78, 1.1, 0.32,
            car_color, 'Vehicle Cabin'
        ))
        
        return meshes
    
    def create_pedestrian(self, x: float, z: float) -> List[go.Mesh3d]:
        """Create a simple pedestrian figure."""
        meshes = []
        
        # Body (cylinder)
        meshes.append(self.create_slab(
            x, z, 0.12, 0.12, 1.1,
            '#f97316', 'Pedestrian'
        ))
        
        # Head (sphere approximation)
        meshes.append(self._create_sphere(
            x, self.y_ground + 1.28, z, 0.18,
            '#fbbf24', 'Pedestrian Head'
        ))
        
        return meshes
    
    def create_cyclist(self, x: float, z: float) -> List[go.Mesh3d]:
        """Create a simple cyclist figure."""
        meshes = []
        
        # Cyclist body
        meshes.append(self.create_slab(
            x, z, 0.15, 0.15, 0.9,
            '#3b82f6', 'Cyclist'
        ))
        
        # Head
        meshes.append(self._create_sphere(
            x, self.y_ground + 1.1, z, 0.15,
            '#60a5fa', 'Cyclist Head'
        ))
        
        return meshes
    
    def create_animated_scene_frames(self, row: pd.Series, num_frames: int = 30) -> List[go.Figure]:
        """
        Create multiple frames for animation showing vehicles, pedestrians, and cyclists moving.
        
        Args:
            row: DataFrame row with intersection data
            num_frames: Number of animation frames
        
        Returns:
            List of Plotly figures for each frame
        """
        frames = []
        
        for frame_idx in range(num_frames):
            # Calculate progress (0 to 1)
            progress = frame_idx / num_frames
            
            # Create scene for this frame
            fig = self.create_complete_scene(row, redesigned=False)
            
            # Add moving vehicles
            layout = self.generate_layout_from_row(row, redesigned=False)
            half = layout['totalWidth'] / 2
            road_x = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] + layout['carriageway'] / 2
            
            # Add 3-4 vehicles at different positions
            num_vehicles = 3
            for i in range(num_vehicles):
                # Calculate vehicle position based on frame
                z_offset = (progress + i/num_vehicles) * self.segment_length
                if z_offset > self.segment_length/2:
                    z_offset -= self.segment_length
                z_pos = -self.segment_length/2 + z_offset
                
                # Lane position
                lane_offset = (i - num_vehicles/2) * (layout['carriageway'] / num_vehicles)
                x_pos = road_x + lane_offset
                
                vehicle_meshes = self.create_vehicle(x_pos, z_pos, i)
                for mesh in vehicle_meshes:
                    fig.add_trace(mesh)
            
            frames.append(fig)
        
        return frames
    
    def create_complete_scene(self, row: pd.Series, redesigned: bool = False, 
                             include_animated: bool = True, animation_frame: int = 0) -> go.Figure:
        """
        Create a complete 3D street scene.
        
        Args:
            row: DataFrame row with intersection data
            redesigned: If True, show optimized IRC:103 layout
            include_animated: If True, include vehicles, pedestrians, cyclists
            animation_frame: Frame number for animation (0-29)
        
        Returns:
            Plotly Figure with 3D scene
        """
        layout = self.generate_layout_from_row(row, redesigned)
        meshes = []
        
        # Calculate positions
        half = layout['totalWidth'] / 2
        fpLX = -half + layout['footpathL'] / 2
        muzLX = -half + layout['footpathL'] + layout['muzL'] / 2
        cycLX = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] / 2
        roadX = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] + layout['carriageway'] / 2
        muzRX = roadX + layout['carriageway']/2 + layout['muzR']/2
        cycRX = roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack']/2
        fpRW = half - (roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack'])
        fpRX = roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack'] + fpRW/2
        
        # Ground plane
        meshes.append(self.create_slab(
            0, 0, layout['totalWidth'] + 8, self.segment_length + 8,
            0.06, self.colors['ground'], 'Ground'
        ))
        
        # Footpaths
        meshes.extend(self.create_footpath(fpLX, layout['footpathL']))
        meshes.extend(self.create_footpath(fpRX, max(0.1, fpRW)))
        
        # Green zones (only in redesigned)
        if redesigned and layout['muzL'] > 0.4:
            meshes.extend(self.create_green_muz(muzLX, layout['muzL']))
        if redesigned and layout['muzR'] > 0.4:
            meshes.extend(self.create_green_muz(muzRX, layout['muzR']))
        
        # Cycle tracks (only in redesigned)
        if redesigned and layout['cycleTrack'] > 0.5:
            meshes.extend(self.create_cycle_track(cycLX, layout['cycleTrack']))
            meshes.extend(self.create_cycle_track(cycRX, layout['cycleTrack']))
        
        # Carriageway
        meshes.extend(self.create_carriageway(layout))
        
        # Crosswalk
        meshes.extend(self.create_crosswalk(roadX, layout['carriageway']))
        
        # Trees (only in redesigned with green zones)
        if redesigned and layout['muzL'] > 0.4:
            for z in range(-int(self.segment_length/2) + 5, int(self.segment_length/2), 9):
                meshes.extend(self.create_tree(muzLX, z, scale=0.85))
        
        if redesigned and layout['muzR'] > 0.4:
            for z in range(-int(self.segment_length/2) + 9, int(self.segment_length/2), 9):
                meshes.extend(self.create_tree(muzRX, z, scale=0.9))
        
        # Streetlights
        for z in range(-int(self.segment_length/2) + 7, int(self.segment_length/2), 14):
            meshes.extend(self.create_streetlight(fpRX - 0.2, z))
            if layout['footpathL'] > 1.2:
                meshes.extend(self.create_streetlight(fpLX + 0.2, z + 7))
        
        # Add animated elements
        if include_animated:
            progress = (animation_frame % 30) / 30.0
            
            # Add vehicles on carriageway
            num_vehicles = min(layout['lanes'], 4)
            lane_width = layout['carriageway'] / layout['lanes']
            
            for i in range(num_vehicles):
                # Calculate vehicle position
                z_offset = (progress + i/num_vehicles) * self.segment_length
                if z_offset > self.segment_length/2:
                    z_offset -= self.segment_length
                z_pos = -self.segment_length/2 + z_offset
                
                # Lane position
                lane_x = roadX - layout['carriageway']/2 + lane_width * (i + 0.5)
                
                meshes.extend(self.create_vehicle(lane_x, z_pos, i))
            
            # Add pedestrians on footpaths (only if wide enough)
            if layout['footpathL'] >= 1.4:
                # 2 pedestrians walking
                for i in range(2):
                    z_offset = (progress * 0.3 + i * 0.5) * self.segment_length
                    if z_offset > self.segment_length/2:
                        z_offset -= self.segment_length
                    z_pos = -self.segment_length/2 + z_offset
                    
                    meshes.extend(self.create_pedestrian(fpLX - 0.3, z_pos))
            
            if fpRW >= 1.4:
                z_offset = (progress * 0.25) * self.segment_length
                if z_offset > self.segment_length/2:
                    z_offset -= self.segment_length
                z_pos = -self.segment_length/2 + z_offset
                
                meshes.extend(self.create_pedestrian(fpRX + 0.2, z_pos))
            
            # Add cyclists on cycle tracks (only in redesigned)
            if redesigned and layout['cycleTrack'] > 0.5:
                # 2 cyclists
                for i in range(2):
                    z_offset = (progress * 0.4 + i * 0.5) * self.segment_length
                    if z_offset > self.segment_length/2:
                        z_offset -= self.segment_length
                    z_pos = -self.segment_length/2 + z_offset
                    
                    meshes.extend(self.create_cyclist(cycLX, z_pos))
        
        # Create figure
        fig = go.Figure(data=meshes)
        
        # Set layout
        status = "IRC:103 Optimised · NACTO-compliant" if redesigned else "Existing Conditions"
        street_name = row.get('name', 'Street')
        
        fig.update_layout(
            title=dict(
                text=f"<b>{street_name.upper()}</b><br><sub>{status}</sub>",
                font=dict(size=20, family="Space Grotesk, sans-serif", color="#f8fafc"),
                x=0.5,
                xanchor='center',
            ),
            scene=dict(
                xaxis=dict(visible=False, range=[-layout['totalWidth']/2 - 5, layout['totalWidth']/2 + 5]),
                yaxis=dict(visible=False, range=[-2, 8]),
                zaxis=dict(visible=False, range=[-self.segment_length/2 - 5, self.segment_length/2 + 5]),
                camera=dict(
                    eye=dict(x=0, y=1.4, z=2.6),
                    center=dict(x=0, y=0, z=0),
                    up=dict(x=0, y=1, z=0)
                ),
                aspectmode='manual',
                aspectratio=dict(x=1, y=0.3, z=2),
                bgcolor='#060b18',
            ),
            paper_bgcolor='#060b18',
            plot_bgcolor='#060b18',
            showlegend=False,
            margin=dict(l=0, r=0, t=60, b=0),
            height=700,
        )
        
        return fig
    
    def create_comparison_view(self, row: pd.Series) -> Tuple[go.Figure, go.Figure]:
        """
        Create side-by-side before/after comparison.
        
        Returns:
            Tuple of (before_figure, after_figure)
        """
        before_fig = self.create_complete_scene(row, redesigned=False)
        after_fig = self.create_complete_scene(row, redesigned=True)
        
        return before_fig, after_fig
    
    def get_stats_data(self, row: pd.Series, redesigned: bool = False) -> Dict:
        """
        Get statistics for the stats bar display.
        
        Args:
            row: DataFrame row with intersection data
            redesigned: If True, calculate for optimized layout
        
        Returns:
            Dictionary with statistics
        """
        if redesigned:
            # Calculate improved scores
            danger_score = max(1.0, row.get('danger_score', 5.0) * 0.4)
            accessibility = min(100, row.get('accessibility_score', 50) * 1.6)
            sustainability = min(100, row.get('sustainability_score', 50) * 1.5)
            walkability = min(100, row.get('walkability_index', 50) * 1.4)
            
            # Estimate cost per km (in Crores)
            length_km = 1.0  # Assuming 1km for estimation
            cost_min = 1.05 + (length_km * 0.3)
            cost_max = 1.3 + (length_km * 0.3)
            cost_str = f"₹{cost_min:.2f}–{cost_max:.2f}Cr/km"
        else:
            danger_score = row.get('danger_score', 5.0)
            accessibility = row.get('accessibility_score', 50)
            sustainability = row.get('sustainability_score', 50)
            walkability = row.get('walkability_index', 50)
            cost_str = "—"
        
        return {
            'danger_score': round((10 - danger_score) / 10 * 100, 1),  # Invert for display
            'accessibility': round(accessibility, 1),
            'sustainability': round(sustainability, 1),
            'walkability': round(walkability, 1),
            'status': '⚡ OPTIMIZED' if redesigned else 'EXISTING',
            'cost': cost_str,
        }
    
    def create_transformation_animation(self, row: pd.Series, num_steps: int = 20) -> go.Figure:
        """
        Create an animated transformation from existing to optimized layout.
        
        Args:
            row: DataFrame row with intersection data
            num_steps: Number of interpolation steps
        
        Returns:
            Plotly Figure with animation frames
        """
        # Get before and after layouts
        layout_before = self.generate_layout_from_row(row, redesigned=False)
        layout_after = self.generate_layout_from_row(row, redesigned=True)
        
        frames = []
        
        for step in range(num_steps + 1):
            progress = step / num_steps
            
            # Interpolate layout dimensions
            layout_current = {}
            for key in layout_before.keys():
                if isinstance(layout_before[key], (int, float)):
                    layout_current[key] = layout_before[key] + (layout_after[key] - layout_before[key]) * progress
                else:
                    layout_current[key] = layout_before[key]
            
            # Create scene for this step
            # For simplicity, we'll create discrete steps
            redesigned = progress > 0.5
            fig = self.create_complete_scene(row, redesigned=redesigned, include_animated=True, animation_frame=step)
            
            frames.append(go.Frame(
                data=fig.data,
                name=f'frame{step}',
                layout=fig.layout
            ))
        
        # Create initial figure
        initial_fig = self.create_complete_scene(row, redesigned=False, include_animated=True)
        
        # Add frames to figure
        initial_fig.frames = frames
        
        # Add play button
        initial_fig.update_layout(
            updatemenus=[{
                'type': 'buttons',
                'showactive': False,
                'buttons': [
                    {
                        'label': '▶ Play Transformation',
                        'method': 'animate',
                        'args': [None, {
                            'frame': {'duration': 200, 'redraw': True},
                            'fromcurrent': True,
                            'mode': 'immediate',
                            'transition': {'duration': 100}
                        }]
                    },
                    {
                        'label': '⏸ Pause',
                        'method': 'animate',
                        'args': [[None], {
                            'frame': {'duration': 0, 'redraw': False},
                            'mode': 'immediate',
                            'transition': {'duration': 0}
                        }]
                    }
                ],
                'x': 0.5,
                'xanchor': 'center',
                'y': 0.02,
                'yanchor': 'bottom'
            }],
            sliders=[{
                'active': 0,
                'steps': [
                    {
                        'args': [[f'frame{k}'], {
                            'frame': {'duration': 0, 'redraw': True},
                            'mode': 'immediate',
                            'transition': {'duration': 0}
                        }],
                        'label': f'{int(k/num_steps*100)}%',
                        'method': 'animate'
                    }
                    for k in range(num_steps + 1)
                ],
                'x': 0.1,
                'len': 0.8,
                'xanchor': 'left',
                'y': 0,
                'yanchor': 'top',
                'pad': {'b': 10, 't': 50},
                'currentvalue': {
                    'visible': True,
                    'prefix': 'Transformation Progress: ',
                    'xanchor': 'center',
                    'font': {'size': 14, 'color': '#00d4ff'}
                }
            }]
        )
        
        return initial_fig
