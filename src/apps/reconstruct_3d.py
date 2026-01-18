"""
3D 재구성 애플리케이션
STEP 파일을 레이어별로 슬라이싱하여 3D 시각화
"""
import time
import json
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.core.geometry_extractor import GeometryExtractor
from src.visualizers.visualizer_3d import Visualizer3D

# 높이 계산을 위해 직접 import
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRepBndLib import brepbndlib

def main():
    """메인 실행 함수"""
    stp_file = "data/structure.stp"
    layer_height = 10.0 
    
    print(f"--- 3D Reconstruction Start: {stp_file} ---")
    
    try:
        extractor = GeometryExtractor(stp_file)
        
        # 모델 높이(Z) 계산
        bbox = Bnd_Box()
        brepbndlib.Add(extractor.shape, bbox)
        xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()
        
        print(f"Detected Model Height: {zmin:.2f}mm ~ {zmax:.2f}mm")
        
        # 양 끝단 오류 방지를 위해 약간 안쪽으로 범위 설정
        start_z = zmin + 0.1
        end_z = zmax - 0.1
        
        full_layers_data = []
        current_z = start_z
        
        start_time = time.time()
        
        print(f"Extracting layers every {layer_height}mm...")
        while current_z <= end_z:
            profile = extractor.get_final_profile(current_z, verbose=False)
            
            if profile['outer']:
                full_layers_data.append({
                    "z": round(current_z, 2),
                    "data": profile
                })
                print(f"  -> Z={current_z:.2f}mm: {len(profile['outer'])} outer edges")
            
            current_z += layer_height

        elapsed = time.time() - start_time
        print(f"\nProcessing Complete! Extracted {len(full_layers_data)} layers in {elapsed:.2f}s.")
        
        # JSON 저장
        output_file = "output/full_structure_3d.json"
        os.makedirs("output", exist_ok=True)
        with open(output_file, 'w') as f:
            json.dump(full_layers_data, f, indent=4)
        print(f"Saved full 3D data to: {output_file}")
        
        # 3D 시각화 실행
        vis = Visualizer3D()
        vis.plot_3d_stack(full_layers_data, title=f"Reconstructed 3D Path (Layer H={layer_height}mm)")

    except Exception as e:
        print(f"\nError occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
