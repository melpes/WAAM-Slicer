"""
오버레이 시각화 모듈
원본 데이터와 추출된 프로파일을 비교하는 2D 시각화
"""
import matplotlib.pyplot as plt
import numpy as np
import math
from typing import List, Dict

class OverlayVisualizer:
    """원본과 추출 결과를 오버레이하여 비교하는 시각화 클래스"""
    
    def __init__(self):
        pass

    def _plot_edge(self, ax, feat, color, style, alpha, width, label=None):
        """엣지를 matplotlib로 그리기"""
        start = feat['Start']
        end = feat['End']
        
        lbl = label if label else None

        if feat['Type'] == 'Line':
            ax.plot([start[0], end[0]], [start[1], end[1]], 
                    color=color, linestyle=style, alpha=alpha, linewidth=width, label=lbl)
            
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
            ax.plot(x, y, color=color, linestyle=style, alpha=alpha, linewidth=width, label=lbl)

    def plot_comparison(self, raw_data: List[Dict], final_data: Dict[str, List], title: str):
        """
        원본 데이터와 최종 결과 비교 시각화
        
        Args:
            raw_data: 원본 슬라이스 데이터
            final_data: 추출된 프로파일 데이터 {"outer": [...], "inner": [...]}
            title: 그래프 제목
        """
        fig, ax = plt.subplots(figsize=(10, 10))
        
        # 1. Raw Data (Background)
        if raw_data:
            print(f"Plotting {len(raw_data)} raw edges...")
            for i, feat in enumerate(raw_data):
                lbl = "Raw Geometry" if i == 0 else None
                self._plot_edge(ax, feat, color='gray', style='--', alpha=0.5, width=1, label=lbl)

        # 2. Final Result (Foreground)
        # Outer
        if final_data['outer']:
            print(f"Plotting {len(final_data['outer'])} outer edges...")
            for i, feat in enumerate(final_data['outer']):
                lbl = "Extracted Outer" if i == 0 else None
                self._plot_edge(ax, feat, color='blue', style='-', alpha=1.0, width=2.5, label=lbl)
        
        # Inner (구멍들)
        if final_data['inner']:
            print(f"Plotting {len(final_data['inner'])} inner holes...")
            for i, hole_edges in enumerate(final_data['inner']):
                # 구멍 하나(hole_edges)에 들어있는 엣지들을 순회
                for j, feat in enumerate(hole_edges):
                    lbl = "Extracted Inner" if (i == 0 and j == 0) else None
                    self._plot_edge(ax, feat, color='darkorange', style='-', alpha=1.0, width=2.5, label=lbl)

        ax.set_aspect('equal')
        ax.grid(True, linestyle=':', alpha=0.6)
        ax.set_title(title)
        
        handles, labels = ax.get_legend_handles_labels()
        by_label = dict(zip(labels, handles))
        if by_label:
            ax.legend(by_label.values(), by_label.keys())
            
        plt.show()
