# models/schemas.py

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class BBox:
    x: int
    y: int
    width: int
    height: int


@dataclass
class Detection:
    class_name: str
    bbox: BBox
    confidence: float


@dataclass
class Track:
    person_id: str
    bbox: BBox
    track_confidence: float


@dataclass
class CandidateCell:
    cell_id: str
    score: float
    rank: int


@dataclass
class PersonContext:
    person_id: str
    bbox: BBox
    plotter_overlap: float = 0.0
    dwell_time: float = 0.0
    motion_detected: bool = False
    state: str = "idle"
    candidate_cells: List[CandidateCell] = field(default_factory=list)
    analysis_scope: Optional[str] = None


@dataclass
class EventResult:
    event_type: str
    person_id: str
    analysis_scope: Optional[str] = None
    message: str = ""
