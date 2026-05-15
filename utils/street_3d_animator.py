"""
Enhanced 3D Street Animator with Real-time Animation
Uses Streamlit's session state and auto-rerun for smooth animations
"""

import plotly.graph_objects as go
import numpy as np
from typing import Dict, List, Tuple
import pandas as pd
import time


class Street3DAnimator:
    """
    Enhanced animator with real-time moving elements and smooth transformations.
    """
    
    def __init__(self):
        self.segment_length = 50
        self.y_ground = 0
        
        # Color palette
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
            'vehicle': ['#dc2626', '#1d4ed8', '#15803d', '#d97706', '#7c3aed', '#0891b2'],
            'pedestrian': '#f97316',
            'cyclist': '#3b82f6',
        }
    
    def interpolate_layout(self, layout_before: Dict, layout_after: Dict, progress: float) -> Dict:
        """
        Smoothly interpolate between two layouts.
        
        Args:
            layout_before: Starting layout
            layout_after: Ending layout
            progress: 0.0 to 1.0
        
        Returns:
            Interpolated layout
        """
        layout = {}
        for key in layout_before.keys():
            if isinstance(layout_before[key], (int, float)):
                layout[key] = layout_before[key] + (layout_after[key] - layout_before[key]) * progress
            else:
                layout[key] = layout_after[key] if progress > 0.5 else layout_before[key]
        return layout
    
    def create_dynamic_layout(self, base_width: float, footpath_width: float, 
                            cycle_width: float, green_width: float, num_lanes: int) -> Dict:
        """
        Create layout from user-adjustable parameters.
        
        Args:
            base_width: Base road width
            footpath_width: Footpath width (adjustable)
            cycle_width: Cycle track width (adjustable)
            green_width: Green zone width (adjustable)
            num_lanes: Number of vehicle lanes (adjustable)
        
        Returns:
            Layout dictionary
        """
        carriageway = base_width * 0.6
        total_width = footpath_width * 2 + green_width * 2 + cycle_width * 2 + carriageway
        
        return {
            'totalWidth': total_width,
            'footpathL': footpath_width,
            'footpathR': footpath_width,
            'muzL': green_width,
            'muzR': green_width,
            'cycleTrack': cycle_width,
            'carriageway': carriageway,
            'lanes': num_lanes,
        }
    
    def create_slab(self, x: float, z: float, width: float, depth: float, 
                    height: float, color: str, name: str = "") -> go.Mesh3d:
        """Create a 3D box mesh."""
        x_coords = [x - width/2, x + width/2]
        y_coords = [self.y_ground, self.y_ground + height]
        z_coords = [z - depth/2, z + depth/2]
        
        vertices = []
        for xi in x_coords:
            for yi in y_coords:
                for zi in z_coords:
                    vertices.append([xi, yi, zi])
        
        vertices = np.array(vertices)
        
        faces = [
            [0, 1, 3], [0, 3, 2],
            [4, 6, 7], [4, 7, 5],
            [0, 2, 6], [0, 6, 4],
            [1, 5, 7], [1, 7, 3],
            [0, 4, 5], [0, 5, 1],
            [2, 3, 7], [2, 7, 6],
        ]
        
        i, j, k = zip(*faces)
        
        return go.Mesh3d(
            x=vertices[:, 0], y=vertices[:, 1], z=vertices[:, 2],
            i=list(i), j=list(j), k=list(k),
            color=color, opacity=1.0, name=name, hoverinfo='name',
            lighting=dict(ambient=0.5, diffuse=0.8, specular=0.3, roughness=0.8),
        )
    
    def create_moving_vehicle(self, x: float, z: float, color: str) -> List[go.Mesh3d]:
        """Create a vehicle at specific position."""
        meshes = []
        meshes.append(self.create_slab(x, z, 0.9, 1.8, 0.45, color, 'Vehicle'))
        meshes.append(self.create_slab(x, z, 0.78, 1.1, 0.32, color, 'Cabin'))
        return meshes
    
    def create_moving_pedestrian(self, x: float, z: float) -> List[go.Mesh3d]:
        """Create a pedestrian at specific position."""
        meshes = []
        meshes.append(self.create_slab(x, z, 0.12, 0.12, 1.1, self.colors['pedestrian'], 'Pedestrian'))
        # Simple head
        meshes.append(self.create_slab(x, z, 0.18, 0.18, 0.18, '#fbbf24', 'Head'))
        return meshes
    
    def create_moving_cyclist(self, x: float, z: float) -> List[go.Mesh3d]:
        """Create a cyclist at specific position."""
        meshes = []
        meshes.append(self.create_slab(x, z, 0.15, 0.15, 0.9, self.colors['cyclist'], 'Cyclist'))
        meshes.append(self.create_slab(x, z, 0.15, 0.15, 0.15, '#60a5fa', 'Head'))
        return meshes
    
    def calculate_positions(self, layout: Dict, time_offset: float) -> Dict:
        """
        Calculate positions of all moving elements based on time.
        
        Args:
            layout: Street layout
            time_offset: Time in seconds (for animation)
        
        Returns:
            Dictionary with positions of vehicles, pedestrians, cyclists
        """
        half = layout['totalWidth'] / 2
        road_x = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] + layout['carriageway'] / 2
        fp_left_x = -half + layout['footpathL'] / 2
        fp_right_x = half - layout['footpathR'] / 2
        cycle_left_x = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] / 2
        
        positions = {
            'vehicles': [],
            'pedestrians': [],
            'cyclists': []
        }
        
        # Calculate vehicle positions
        num_vehicles = min(int(layout['lanes']), 4)
        lane_width = layout['carriageway'] / layout['lanes']
        
        for i in range(num_vehicles):
            # Each vehicle moves at different speed
            speed = 0.5 + i * 0.2  # meters per second
            z_pos = ((time_offset * speed + i * 15) % self.segment_length) - self.segment_length/2
            lane_x = road_x - layout['carriageway']/2 + lane_width * (i + 0.5)
            color = self.colors['vehicle'][i % len(self.colors['vehicle'])]
            
            positions['vehicles'].append({
                'x': lane_x,
                'z': z_pos,
                'color': color
            })
        
        # Calculate pedestrian positions (if footpath is wide enough)
        if layout['footpathL'] >= 1.4:
            for i in range(2):
                speed = 0.15 + i * 0.05  # slower than vehicles
                z_pos = ((time_offset * speed + i * 20) % self.segment_length) - self.segment_length/2
                
                positions['pedestrians'].append({
                    'x': fp_left_x - 0.3,
                    'z': z_pos
                })
        
        if layout['footpathR'] >= 1.4:
            speed = 0.12
            z_pos = ((time_offset * speed + 10) % self.segment_length) - self.segment_length/2
            
            positions['pedestrians'].append({
                'x': fp_right_x + 0.2,
                'z': z_pos
            })
        
        # Calculate cyclist positions (if cycle track exists)
        if layout['cycleTrack'] > 0.5:
            for i in range(2):
                speed = 0.35 + i * 0.1  # faster than pedestrians, slower than vehicles
                z_pos = ((time_offset * speed + i * 18) % self.segment_length) - self.segment_length/2
                
                positions['cyclists'].append({
                    'x': cycle_left_x,
                    'z': z_pos
                })
        
        return positions
    
    def create_street_infrastructure(self, layout: Dict) -> List[go.Mesh3d]:
        """Create static street infrastructure (roads, footpaths, etc.)."""
        meshes = []
        
        half = layout['totalWidth'] / 2
        fpLX = -half + layout['footpathL'] / 2
        muzLX = -half + layout['footpathL'] + layout['muzL'] / 2
        cycLX = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] / 2
        roadX = -half + layout['footpathL'] + layout['muzL'] + layout['cycleTrack'] + layout['carriageway'] / 2
        muzRX = roadX + layout['carriageway']/2 + layout['muzR']/2
        cycRX = roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack']/2
        fpRW = half - (roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack'])
        fpRX = roadX + layout['carriageway']/2 + layout['muzR'] + layout['cycleTrack'] + fpRW/2
        
        # Ground
        meshes.append(self.create_slab(0, 0, layout['totalWidth'] + 8, self.segment_length + 8,
                                      0.06, self.colors['ground'], 'Ground'))
        
        # Footpaths
        if layout['footpathL'] > 0.3:
            meshes.append(self.create_slab(fpLX, 0, layout['footpathL'], self.segment_length,
                                          0.08, self.colors['footpath'], 'Footpath L'))
        if fpRW > 0.3:
            meshes.append(self.create_slab(fpRX, 0, fpRW, self.segment_length,
                                          0.08, self.colors['footpath'], 'Footpath R'))
        
        # Green zones
        if layout['muzL'] > 0.4:
            meshes.append(self.create_slab(muzLX, 0, layout['muzL'], self.segment_length,
                                          0.07, self.colors['green_muz'], 'Green L'))
        if layout['muzR'] > 0.4:
            meshes.append(self.create_slab(muzRX, 0, layout['muzR'], self.segment_length,
                                          0.07, self.colors['green_muz'], 'Green R'))
        
        # Cycle tracks
        if layout['cycleTrack'] > 0.5:
            meshes.append(self.create_slab(cycLX, 0, layout['cycleTrack'], self.segment_length,
                                          0.06, self.colors['cycle_track'], 'Cycle L'))
            meshes.append(self.create_slab(cycRX, 0, layout['cycleTrack'], self.segment_length,
                                          0.06, self.colors['cycle_track'], 'Cycle R'))
        
        # Carriageway
        meshes.append(self.create_slab(roadX, 0, layout['carriageway'], self.segment_length,
                                      0.04, self.colors['carriageway'], 'Road'))
        
        # Center line
        meshes.append(self.create_slab(roadX, 0, 0.12, self.segment_length,
                                      0.05, self.colors['center_line'], 'Center Line'))
        
        # Crosswalk
        for i in range(6):
            x_pos = roadX - layout['carriageway']/2 + (layout['carriageway']/11) * (2*i + 0.5)
            meshes.append(self.create_slab(x_pos, 0, layout['carriageway']/11, 3.5,
                                          0.05, self.colors['crosswalk'], 'Crosswalk'))
        
        return meshes
    
    def create_complete_animated_scene(self, layout: Dict, time_offset: float, 
                                      street_name: str = "Street") -> go.Figure:
        """
        Create complete scene with moving elements.
        
        Args:
            layout: Street layout
            time_offset: Time for animation
            street_name: Name of the street
        
        Returns:
            Plotly Figure
        """
        meshes = []
        
        # Add infrastructure
        meshes.extend(self.create_street_infrastructure(layout))
        
        # Add moving elements
        positions = self.calculate_positions(layout, time_offset)
        
        # Add vehicles
        for veh in positions['vehicles']:
            meshes.extend(self.create_moving_vehicle(veh['x'], veh['z'], veh['color']))
        
        # Add pedestrians
        for ped in positions['pedestrians']:
            meshes.extend(self.create_moving_pedestrian(ped['x'], ped['z']))
        
        # Add cyclists
        for cyc in positions['cyclists']:
            meshes.extend(self.create_moving_cyclist(cyc['x'], cyc['z']))
        
        # Create figure
        fig = go.Figure(data=meshes)
        
        fig.update_layout(
            title=dict(
                text=f"<b>{street_name.upper()}</b>",
                font=dict(size=20, family="Space Grotesk, sans-serif", color="#f8fafc"),
                x=0.5, xanchor='center',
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
