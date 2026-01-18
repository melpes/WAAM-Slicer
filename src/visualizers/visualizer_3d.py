"""
3D 시각화 모듈
PyVista를 사용한 3D 레이어 스택 시각화
"""
import numpy as np
import pyvista as pv

class Visualizer3D:
    """3D 지오메트리 시각화 클래스"""
    
    def __init__(self):
        pass

    def _generate_points(self, edge_data):
        """
        엣지 데이터에서 포인트 생성
        geometry_extractor에서 제공한 'Points' 데이터를 사용
        """
        # 1. geometry_extractor에서 'Points'를 보내준 경우 (권장)
        if 'Points' in edge_data and edge_data['Points']:
            return np.array(edge_data['Points'])
            
        # 2. 만약 구버전이라 'Points'가 없다면 기존 방식 Fallback (직선으로 처리)
        p_start = np.array(edge_data['Start'])
        p_end = np.array(edge_data['End'])
        return np.linspace(p_start, p_end, 2)

    def _create_polydata_from_layers(self, layers_data):
        """레이어 데이터에서 PyVista PolyData 생성"""
        outer_lines, outer_points = [], []
        inner_lines, inner_points = [], []
        o_offset, i_offset = 0, 0

        for layer in layers_data:
            data = layer['data']
            
            # Outer Edges
            for edge in data.get('outer', []):
                pts = self._generate_points(edge)
                n_pts = len(pts)
                if n_pts < 2: continue
                
                indices = np.arange(o_offset, o_offset + n_pts)
                line_cell = np.hstack(([n_pts], indices))
                outer_lines.append(line_cell)
                outer_points.append(pts)
                o_offset += n_pts
                
            # Inner Edges (Holes)
            for hole in data.get('inner', []):
                for edge in hole:
                    pts = self._generate_points(edge)
                    n_pts = len(pts)
                    if n_pts < 2: continue
                    
                    indices = np.arange(i_offset, i_offset + n_pts)
                    line_cell = np.hstack(([n_pts], indices))
                    inner_lines.append(line_cell)
                    inner_points.append(pts)
                    i_offset += n_pts

        mesh_outer = None
        if outer_points:
            all_o_pts = np.vstack(outer_points)
            all_o_lines = np.hstack(outer_lines)
            mesh_outer = pv.PolyData(all_o_pts)
            mesh_outer.lines = all_o_lines

        mesh_inner = None
        if inner_points:
            all_i_pts = np.vstack(inner_points)
            all_i_lines = np.hstack(inner_lines)
            mesh_inner = pv.PolyData(all_i_pts)
            mesh_inner.lines = all_i_lines
            
        return mesh_outer, mesh_inner

    def plot_3d_stack(self, layers_data, title="3D Stack Visualization"):
        """
        3D 레이어 스택 시각화
        
        Args:
            layers_data: 레이어 데이터 리스트
            title: 창 제목
        """
        print(f"Visualizing {len(layers_data)} layers with PyVista...")
        mesh_outer, mesh_inner = self._create_polydata_from_layers(layers_data)
        
        plotter = pv.Plotter(title=title)
        plotter.set_background('white')
        
        # Outer: 투명한 튜브
        actor_outer = None
        if mesh_outer:
            actor_outer = plotter.add_mesh(mesh_outer, color='blue', 
                                         render_lines_as_tubes=True, line_width=2, 
                                         opacity=0.3, 
                                         label='Outer')
            
        # Inner: 진한 튜브
        actor_inner = None
        if mesh_inner:
            actor_inner = plotter.add_mesh(mesh_inner, color='red', 
                                         render_lines_as_tubes=True, line_width=3, 
                                         label='Inner (Holes)')

        # 체크박스 UI
        def toggle_outer(flag):
            if actor_outer: actor_outer.SetVisibility(flag)
        def toggle_inner(flag):
            if actor_inner: actor_inner.SetVisibility(flag)

        if actor_outer:
            plotter.add_checkbox_button_widget(toggle_outer, value=True, color_on='blue', color_off='grey', position=(10, 10))
            plotter.add_text("Outer", position=(45, 15), color='black', font_size=10)
        if actor_inner:
            plotter.add_checkbox_button_widget(toggle_inner, value=True, color_on='red', color_off='grey', position=(10, 50))
            plotter.add_text("Inner", position=(45, 55), color='black', font_size=10)

        plotter.add_axes()
        plotter.show_grid()
        plotter.reset_camera()
        print("Interactive window opened.")
        plotter.show()
