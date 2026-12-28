"""C-03. A blank independent RGB frame supplies no game observation."""
from types import SimpleNamespace
import numpy as np
from airhockey.perception.vision import Fusion
from airhockey.perception.vision_lab import ColorFusion

def test_vision_blank():
    for typ in (Fusion,ColorFusion):
        camera=object.__new__(typ)
        camera.w,camera.h=320,180
        camera.bg={"top":np.zeros((180,320),dtype=np.int16)}
        m=SimpleNamespace(camera=lambda n: SimpleNamespace(id=0),cam_fovy=[45.0])
        d=SimpleNamespace(cam_xpos=np.array([[0.,0.,1.]]))
        assert camera.detect(m,d,'top',np.zeros((180,320,3),np.uint8)) is None
