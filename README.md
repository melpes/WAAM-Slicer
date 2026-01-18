# WAAM Slicer

STEP 파일에서 3D 지오메트리를 추출하고 레이어별로 슬라이싱하는 도구입니다.

## 프로젝트 구조

```
WAAM-Slicer/
├── src/
│   ├── core/                    # 핵심 지오메트리 처리
│   │   ├── __init__.py
│   │   └── geometry_extractor.py
│   ├── visualizers/             # 시각화 모듈
│   │   ├── __init__.py
│   │   ├── visualizer_3d.py     # 3D 시각화
│   │   ├── face_visualizer.py   # 면 조각 시각화
│   │   └── overlay_visualizer.py # 오버레이 비교
│   └── apps/                    # 실행 가능한 애플리케이션
│       ├── __init__.py
│       ├── reconstruct_3d.py    # 3D 재구성
│       └── overlay_debug.py     # 디버깅 도구
├── data/                        # 입력 데이터 (Git 제외)
│   └── structure.stp
├── output/                      # 출력 결과 (Git 제외)
├── .gitignore
└── README.md
```

## 설치

### 1. 저장소 클론

```bash
git clone https://github.com/your-username/WAAM-Slicer.git
cd WAAM-Slicer
```

### 2. 필수 패키지 설치

```bash
pip install -r requirements.txt
```

또는 개별 설치:

```bash
pip install pythonocc-core pyvista matplotlib numpy
```

### 3. 데이터 준비

`data/` 폴더를 생성하고 STEP 파일을 넣어주세요:

```bash
mkdir data
# data/structure.stp 파일을 복사
```

## 사용법

### 1. 3D 재구성 (전체 레이어 슬라이싱)

STEP 파일을 레이어별로 슬라이싱하여 3D로 시각화합니다.

```bash
python src/apps/reconstruct_3d.py
```

**입력:**
- `data/structure.stp` - STEP 형식의 3D 모델 파일

**출력:**
- `output/full_structure_3d.json` - 모든 레이어의 프로파일 데이터
- 3D 인터랙티브 뷰어 창 (PyVista)

**설정 변경:**

`src/apps/reconstruct_3d.py` 파일에서 레이어 간격을 조정할 수 있습니다:

```python
layer_height = 10.0  # 레이어 간격 (mm)
```

**3D 뷰어 조작법:**
- 마우스 좌클릭 드래그: 회전
- 마우스 휠: 확대/축소
- 마우스 우클릭 드래그: 이동
- 체크박스: Outer/Inner 레이어 표시/숨김

---

### 2. 오버레이 디버깅 (특정 높이 분석)

특정 높이에서 원본 데이터와 추출 결과를 비교합니다.

```bash
python src/apps/overlay_debug.py
```

**입력:**
- `data/structure.stp` - STEP 형식의 3D 모델 파일

**출력:**
- `output/slice_z{높이}.json` - 해당 높이의 프로파일 데이터
- 2D 비교 그래프 (Matplotlib)

**설정 변경:**

`src/apps/overlay_debug.py` 파일에서 디버깅 옵션을 조정할 수 있습니다:

```python
target_z = 450           # 디버깅할 Z 높이 (mm)
SHOW_FRAGMENTS = False   # 조각난 면 시각화 (True/False)
SHOW_FUSE = False        # 합쳐진 면 시각화 (True/False)
```

**그래프 해석:**
- 회색 점선: 원본 슬라이스 데이터
- 파란색 실선: 추출된 외곽선 (Outer)
- 주황색 실선: 추출된 구멍 (Inner)

## 주요 기능

### GeometryExtractor (core/geometry_extractor.py)

- STEP 파일 로드 및 파싱
- 지정된 높이에서 단면 프로파일 추출
- 외곽선(outer)과 구멍(inner) 자동 분류
- Boolean 연산을 통한 정확한 슬라이싱

### Visualizer3D (visualizers/visualizer_3d.py)

- PyVista를 사용한 3D 시각화
- 레이어별 색상 구분
- 인터랙티브 뷰어 (회전, 확대/축소)

### OverlayVisualizer (visualizers/overlay_visualizer.py)

- 원본 데이터와 추출 결과 비교
- 2D 평면 시각화
- 디버깅 및 검증용

## 데이터 형식

### 프로파일 데이터 구조

```json
{
  "outer": [
    {
      "Type": "Line",
      "Start": [x, y, z],
      "End": [x, y, z],
      "Points": [[x, y, z], ...]
    },
    {
      "Type": "Circle",
      "Start": [x, y, z],
      "End": [x, y, z],
      "Center": [x, y, z],
      "Radius": r,
      "Points": [[x, y, z], ...]
    }
  ],
  "inner": [
    [/* 구멍1의 엣지들 */],
    [/* 구멍2의 엣지들 */]
  ]
}
```

## 개발 가이드

### 새로운 시각화 추가

1. `src/visualizers/` 폴더에 새로운 모듈 생성
2. `src/visualizers/__init__.py`에 클래스 등록

```python
# src/visualizers/my_visualizer.py
class MyVisualizer:
    def plot(self, data):
        # 시각화 로직
        pass
```

### 새로운 애플리케이션 추가

1. `src/apps/` 폴더에 새로운 스크립트 생성
2. 경로 설정 코드 추가:

```python
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from src.core.geometry_extractor import GeometryExtractor
```

### 코드 구조

```python
# 지오메트리 추출
extractor = GeometryExtractor("data/structure.stp")

# 특정 높이에서 프로파일 추출
profile = extractor.get_final_profile(z_height=100.0)

# 결과 구조
# profile = {
#     "outer": [edge1, edge2, ...],  # 외곽선
#     "inner": [[edge1, edge2], ...]  # 구멍들
# }
```

## 문제 해결

### pythonocc-core 설치 오류

pythonocc-core는 conda를 통한 설치를 권장합니다:

```bash
conda install -c conda-forge pythonocc-core
```

### STEP 파일을 찾을 수 없음

`data/` 폴더가 존재하고 `structure.stp` 파일이 있는지 확인하세요:

```bash
ls data/structure.stp
```

### 시각화 창이 열리지 않음

백엔드 설정을 확인하세요:

```python
# matplotlib 백엔드 변경
import matplotlib
matplotlib.use('TkAgg')  # 또는 'Qt5Agg'
```

## 라이선스

MIT License

## 기여

이슈 및 풀 리퀘스트를 환영합니다.

## 문의

프로젝트 관련 문의사항은 이슈를 통해 남겨주세요.
