"""
면 시각화 모듈
디버깅용 면 조각 시각화
"""
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import numpy as np
import math
from typing import List, Dict

class FaceVisualizer:
    """면 조각들을 색상별로 구분하여 시각화하는 클래스"""
    
    def __init__(self):
        pass

    def _plot_edge(self, ax, feat, color, linewidth=1.5):
        """엣지를 matplotlib로 그리기"""
        start = feat['Start']
        end = feat['End']
        
        if feat['Type'] == 'Line':
            ax.plot([start[0], end[0]], [start[1], end[1]], 
                    color=color, linewidth=linewidth, alpha=0.9)
            
        elif feat['Type'] == 'Circle':
            center = feat['Center']
            radius = feat['Radius']
            
            ts = np.arctan2(start[1] - center[1], start[0] - center[0])
            te = np.arctan2(end[1] - center[1], end[0] - center[0])
            
            dist = math.sqrt((start[0]-end[0])**2 + (start[1]-end[1])**2)
            if dist < 1e-3:
                t = np.linspace(0, 2*np.pi, 100)
            else:
                if np.abs(te - ts) > np.pi:
                    if te > ts: ts += 2*np.pi
                    else: te += 2*np.pi
                t = np.linspace(ts, te, 50)

            x = center[0] + radius * np.cos(t)
            y = center[1] + radius * np.sin(t)
            ax.plot(x, y, color=color, linewidth=linewidth, alpha=0.9)

    def plot_fragments(self, faces_data: List[List[Dict]], title: str):
        """
        면 조각들을 색상별로 구분하여 시각화
        
        Args:
            faces_data: [[Edge, Edge...], [Edge, Edge...], ...] 
                       각 내부 리스트가 하나의 'Face'를 구성하는 엣지들
            title: 그래프 제목
        """
        fig, ax = plt.subplots(figsize=(10, 10))
        
        num_faces = len(faces_data)
        if num_faces == 0:
            print(f"[{title}] No faces to visualize.")
            plt.close(fig)
            return

        # 무지개 색상맵 생성
        colors = cm.jet(np.linspace(0, 1, num_faces))
        
        print(f"[{title}] Visualizing {num_faces} components...")
        
        for i, face_edges in enumerate(faces_data):
            c = colors[i]
            # 범례용 더미 플롯
            ax.plot([], [], color=c, label=f"Face {i+1} ({len(face_edges)} edges)")
            
            for edge in face_edges:
                self._plot_edge(ax, edge, color=c)

        ax.set_aspect('equal')
        ax.grid(True, linestyle=':', alpha=0.5)
        ax.set_title(title)
        
        # 범례가 너무 많으면 생략
        if num_faces <= 20:
            ax.legend(loc='upper right', fontsize='small')
            
        plt.show() # 블로킹 모드
