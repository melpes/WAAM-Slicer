"""
WAAM Slicer - 지오메트리 추출 모듈
3D STEP 파일에서 단면 프로파일을 추출하는 핵심 모듈
"""
import math
import json
from typing import List, Dict, Tuple, Any

# PythonOCC imports
from OCC.Core.STEPControl import STEPControl_Reader
from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Common, BRepAlgoAPI_Fuse
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_MakeFace, BRepBuilderAPI_MakeWire, BRepBuilderAPI_MakeEdge
from OCC.Core.BRepTools import breptools
from OCC.Core.gp import gp_Pln, gp_Dir, gp_Pnt, gp_Pnt2d
from OCC.Core.TopExp import TopExp_Explorer
from OCC.Core.TopoDS import topods, TopoDS_Wire, TopoDS_Face, TopoDS_Compound, TopoDS_Edge, TopoDS_Shape
from OCC.Core.TopAbs import TopAbs_EDGE, TopAbs_WIRE, TopAbs_FACE, TopAbs_SHAPE, TopAbs_IN
from OCC.Core.BRepAdaptor import BRepAdaptor_Curve
from OCC.Core.GeomAbs import GeomAbs_Line, GeomAbs_Circle
from OCC.Core.BRepBndLib import brepbndlib
from OCC.Core.Bnd import Bnd_Box
from OCC.Core.BRep import BRep_Builder, BRep_Tool
from OCC.Core.ShapeAnalysis import ShapeAnalysis_FreeBounds
from OCC.Core.BRepGProp import brepgprop
from OCC.Core.GProp import GProp_GProps
from OCC.Core.BRepTopAdaptor import BRepTopAdaptor_FClass2d
from OCC.Core.TopTools import TopTools_ListOfShape

# 교차 계산용 모듈 (Point in Face 검사용)
from OCC.Core.GeomAPI import GeomAPI_ProjectPointOnSurf
from OCC.Core.BRepBuilderAPI import BRepBuilderAPI_MakeEdge

# 시각화 모듈 동적 임포트
try:
    from src.visualizers.face_visualizer import FaceVisualizer
except ImportError:
    FaceVisualizer = None

class GeometryExtractor:
    """STEP 파일에서 지오메트리를 추출하고 슬라이싱하는 클래스"""
    
    def __init__(self, filepath: str):
        """
        Args:
            filepath: STEP 파일 경로 (data/ 폴더 기준)
        """
        self.filepath = filepath
        self.shape = self._load_stp()

    def _load_stp(self):
        """STEP 파일 로드"""
        reader = STEPControl_Reader()
        if reader.ReadFile(self.filepath) != 1:
            raise FileNotFoundError(f"Cannot read STP file: {self.filepath}")
        reader.TransferRoots()
        return reader.OneShape()

    def get_bounding_box(self) -> Tuple[float, float, float, float]:
        """Xmin, Ymin, Xmax, Ymax 반환"""
        bbox = Bnd_Box()
        brepbndlib.Add(self.shape, bbox)
        xmin, ymin, zmin, xmax, ymax, zmax = bbox.Get()
        return xmin, ymin, xmax, ymax

    def _sample_edge(self, edge, num_points=20) -> List[List[float]]:
        """엣지를 샘플링하여 3D 포인트 리스트 반환"""
        curve = BRepAdaptor_Curve(edge)
        first = curve.FirstParameter()
        last = curve.LastParameter()
        points = []
        # 파라미터 구간을 등분하여 실제 3D 좌표 추출
        for i in range(num_points + 1):
            param = first + (last - first) * (i / num_points)
            p = curve.Value(param)
            points.append([p.X(), p.Y(), p.Z()])
        return points

    def _analyze_edge(self, edge) -> Dict:
        """엣지 분석 및 정보 추출"""
        curve = BRepAdaptor_Curve(edge)
        c_type = curve.GetType()
        p_start = curve.Value(curve.FirstParameter())
        p_end = curve.Value(curve.LastParameter())

        sampled_points = self._sample_edge(edge, num_points=32) # 해상도 조절 가능

        data = {
            "Type": "Unknown",
            "Start": [p_start.X(), p_start.Y(), p_start.Z()],
            "End": [p_end.X(), p_end.Y(), p_end.Z()],
            "Points": sampled_points
        }
        
        if c_type == GeomAbs_Line:
            data.update({"Type": "Line"})
        elif c_type == GeomAbs_Circle:
            circle = curve.Circle()
            loc = circle.Location()
            data.update({
                "Type": "Circle", 
                "Center": [loc.X(), loc.Y(), loc.Z()],
                "Radius": circle.Radius()
            })
        return data

    def _extract_edges_from_wire(self, wire: TopoDS_Wire) -> List[Dict]:
        """와이어에서 엣지 추출"""
        features = []
        exp = TopExp_Explorer(wire, TopAbs_EDGE, TopAbs_SHAPE)
        while exp.More():
            edge = exp.Current()
            features.append(self._analyze_edge(edge))
            exp.Next()
        return features
    
    def _extract_edges_from_face(self, face: TopoDS_Face) -> List[Dict]:
        """면에서 엣지 추출"""
        features = []
        exp = TopExp_Explorer(face, TopAbs_EDGE, TopAbs_SHAPE)
        while exp.More():
            features.append(self._analyze_edge(topods.Edge(exp.Current())))
            exp.Next()
        return features

    def _get_wire_area(self, wire: TopoDS_Wire) -> float:
        """와이어로 둘러싸인 면적 계산"""
        try:
            face = BRepBuilderAPI_MakeFace(wire, True).Face()
            gprops = GProp_GProps()
            brepgprop.SurfaceProperties(face, gprops)
            return gprops.Mass()
        except: return 0.0

    def _get_boolean_slice_faces(self, z_height: float) -> List[TopoDS_Face]:
        """부울 연산을 이용한 슬라이스 면 추출"""
        # 1. 솔리드 전체 크기보다 조금 더 큰 평면(Face) 생성
        xmin, ymin, xmax, ymax = self.get_bounding_box()
        margin = max(xmax-xmin, ymax-ymin) * 0.1 + 10.0 # 10% + 10mm 여유
        
        p_min = gp_Pnt(xmin - margin, ymin - margin, z_height)
        p_max = gp_Pnt(xmax + margin, ymax + margin, z_height)
        
        # 사각형 엣지 생성
        e1 = BRepBuilderAPI_MakeEdge(p_min, gp_Pnt(p_max.X(), p_min.Y(), z_height)).Edge()
        e2 = BRepBuilderAPI_MakeEdge(gp_Pnt(p_max.X(), p_min.Y(), z_height), p_max).Edge()
        e3 = BRepBuilderAPI_MakeEdge(p_max, gp_Pnt(p_min.X(), p_max.Y(), z_height)).Edge()
        e4 = BRepBuilderAPI_MakeEdge(gp_Pnt(p_min.X(), p_max.Y(), z_height), p_min).Edge()
        
        # 와이어 및 면 생성
        mw = BRepBuilderAPI_MakeWire()
        mw.Add(e1); mw.Add(e2); mw.Add(e3); mw.Add(e4)
        cutting_plane_face = BRepBuilderAPI_MakeFace(mw.Wire(), True).Face()
        
        # 2. 교집합 연산 (Solid ∩ PlaneFace)
        algo = BRepAlgoAPI_Common(self.shape, cutting_plane_face)
        algo.Build()
        
        if not algo.IsDone():
            return []
            
        # 3. 결과에서 Face 추출
        result_shape = algo.Shape()
        faces = []
        exp = TopExp_Explorer(result_shape, TopAbs_FACE, TopAbs_SHAPE)
        while exp.More():
            faces.append(topods.Face(exp.Current()))
            exp.Next()
            
        return faces

    def get_final_profile(self, z_height: float, verbose: bool = False, 
                          debug_fragments: bool = False, debug_fuse: bool = False) -> Dict[str, Any]:
        """
        지정된 높이에서 최종 프로파일 추출
        
        Args:
            z_height: 슬라이스 높이 (mm)
            verbose: 상세 로그 출력 여부
            debug_fragments: 조각난 면 시각화 여부
            debug_fuse: 합쳐진 면 시각화 여부
            
        Returns:
            {"outer": [...], "inner": [[...], [...]]} 형태의 프로파일 데이터
        """
        
        # 1. Boolean Slice (솔리드 정보를 이용해 정확한 면 추출)
        faces = self._get_boolean_slice_faces(z_height)
        
        if verbose: print(f"    -> Extracted {len(faces)} faces using Boolean Intersection.")

        # [DEBUG 1] Fragments (합치기 전) 시각화
        if debug_fragments and FaceVisualizer:
            fragments_data = [self._extract_edges_from_face(f) for f in faces]
            print(f"    [DEBUG] Plotting {len(fragments_data)} fragments...")
            vis = FaceVisualizer()
            vis.plot_fragments(fragments_data, title=f"1. Fragments (Boolean Slice) at Z={z_height}")

        if not faces: 
            if verbose: print("    -> No faces found at this height.")
            return {"outer": [], "inner": []}

        # 2. Fuse (조각난 면 합치기)
        merged_shape = None
        if len(faces) == 1:
            merged_shape = faces[0]
        else:
            args = TopTools_ListOfShape()
            for f in faces: args.Append(f)
            
            fuser = BRepAlgoAPI_Fuse()
            fuser.SetArguments(args)
            fuser.SetTools(TopTools_ListOfShape())
            fuser.Build()
            if fuser.IsDone(): merged_shape = fuser.Shape()
            else:
                # 실패 시 원본 사용 (Compound)
                comp = TopoDS_Compound()
                builder = BRep_Builder()
                builder.MakeCompound(comp)
                for f in faces: builder.Add(comp, f)
                merged_shape = comp

        # [DEBUG 2] Fuse Result 시각화
        if debug_fuse and FaceVisualizer:
            fused_faces_data = []
            exp_face = TopExp_Explorer(merged_shape, TopAbs_FACE, TopAbs_SHAPE)
            while exp_face.More():
                f = topods.Face(exp_face.Current())
                fused_faces_data.append(self._extract_edges_from_face(f))
                exp_face.Next()
            print(f"    [DEBUG] Plotting {len(fused_faces_data)} fused faces...")
            vis = FaceVisualizer()
            vis.plot_fragments(fused_faces_data, title=f"2. Fused Result at Z={z_height}")

        # 3. Free Bounds (내부 공유 선 제거 & 외곽선 추출)
        final_wires = []
        sa = ShapeAnalysis_FreeBounds(merged_shape, 1e-6) # 정밀도 높게
        closed_wires_compound = sa.GetClosedWires()
        
        # FreeBounds 결과 확인
        chk_exp = TopExp_Explorer(closed_wires_compound, TopAbs_WIRE, TopAbs_SHAPE)
        if chk_exp.More():
            while chk_exp.More():
                w = topods.Wire(chk_exp.Current())
                area = self._get_wire_area(w)
                final_wires.append({'wire': w, 'area': area})
                chk_exp.Next()
        else:
            # Fallback (Fuse 결과 직접 사용)
            if verbose: print("    -> FreeBounds empty. Using raw merged faces.")
            exp_face = TopExp_Explorer(merged_shape, TopAbs_FACE, TopAbs_SHAPE)
            while exp_face.More():
                face = topods.Face(exp_face.Current())
                try:
                    w_outer = breptools.OuterWire(face)
                    area = self._get_wire_area(w_outer)
                    final_wires.append({'wire': w_outer, 'area': area})
                    
                    # Inner wires (Holes) in the face
                    exp_w = TopExp_Explorer(face, TopAbs_WIRE, TopAbs_SHAPE)
                    while exp_w.More():
                        w = topods.Wire(exp_w.Current())
                        if not w.IsSame(w_outer):
                            final_wires.append({'wire': w, 'area': 0.0}) 
                        exp_w.Next()
                except: pass
                exp_face.Next()

        # 4. Classification (Outer vs Inner)
        final_wires.sort(key=lambda x: x['area'], reverse=True)
        
        islands = []
        for item in final_wires:
            candidate_wire = item['wire']
            placed = False
            for island in islands:
                try:
                    outer_face = BRepBuilderAPI_MakeFace(island['outer'], True).Face()
                    exp_e = TopExp_Explorer(candidate_wire, TopAbs_EDGE, TopAbs_SHAPE)
                    if exp_e.More():
                        v_pnt = BRepAdaptor_Curve(exp_e.Current()).Value(0.0)
                        surf = BRep_Tool.Surface(outer_face)
                        u, v = GeomAPI_ProjectPointOnSurf(v_pnt, surf).LowerDistanceParameters()
                        uv_pnt = gp_Pnt2d(u, v)
                        classifier = BRepTopAdaptor_FClass2d(outer_face, 1e-7)
                        state = classifier.Perform(uv_pnt)
                        if state == TopAbs_IN:
                            island['holes'].append(candidate_wire)
                            placed = True
                            break
                except: pass
            if not placed:
                if abs(item['area']) > 1e-3:
                    islands.append({'outer': candidate_wire, 'holes': []})

        all_outers = []
        all_inners = []
        for island in islands:
            all_outers.extend(self._extract_edges_from_wire(island['outer']))
            for hole in island['holes']:
                all_inners.append(self._extract_edges_from_wire(hole))

        return {"outer": all_outers, "inner": all_inners}

    def get_raw_slice(self, z_height: float) -> List[Dict]:
        """
        원본 슬라이스 데이터 추출 (디버깅용)
        
        Args:
            z_height: 슬라이스 높이 (mm)
            
        Returns:
            엣지 정보 리스트
        """
        from OCC.Core.BRepAlgoAPI import BRepAlgoAPI_Section
        plane_geom = gp_Pln(gp_Pnt(0, 0, z_height), gp_Dir(0, 0, 1))
        section_algo = BRepAlgoAPI_Section(self.shape, plane_geom)
        section_algo.ComputePCurveOn1(True)
        section_algo.Approximation(False)
        section_algo.Build()
        raw_section = section_algo.Shape()
        features = []
        exp = TopExp_Explorer(raw_section, TopAbs_EDGE, TopAbs_SHAPE)
        while exp.More():
            features.append(self._analyze_edge(topods.Edge(exp.Current())))
            exp.Next()
        return features

    def save_to_json(self, data, filename):
        """데이터를 JSON 파일로 저장"""
        with open(filename, 'w') as f:
            json.dump(data, f, indent=4)
