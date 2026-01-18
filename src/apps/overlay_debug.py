"""
오버레이 디버깅 애플리케이션
특정 높이에서 원본 데이터와 추출 결과를 비교
"""
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.core.geometry_extractor import GeometryExtractor
from src.visualizers.overlay_visualizer import OverlayVisualizer

def main():
    """메인 실행 함수"""
    stp_file = "data/structure.stp"
    
    # 디버깅할 Z높이
    target_z = 450
    
    # 디버깅 옵션
    SHOW_FRAGMENTS = False
    SHOW_FUSE = False
    
    print(f"--- Overlay Debugging at Z={target_z}mm ---")
    
    try:
        extractor = GeometryExtractor(stp_file)
        
        # 1. 원본 데이터 (Raw)
        raw_edges = extractor.get_raw_slice(target_z)
        
        # 2. 추출 및 디버그 시각화 (함수 내부에서 팝업됨)
        final_profile = extractor.get_final_profile(
            target_z, 
            verbose=True,
            debug_fragments=SHOW_FRAGMENTS,
            debug_fuse=SHOW_FUSE
        )
        
        # JSON 저장
        os.makedirs("output", exist_ok=True)
        extractor.save_to_json(final_profile, f"output/slice_z{target_z}.json")
        
        # 3. 최종 비교 시각화
        print("Displaying Final Overlay...")
        vis = OverlayVisualizer()
        vis.plot_comparison(raw_edges, final_profile, title=f"Final Result at Z={target_z}")
            
    except Exception as e:
        print(f"Error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
