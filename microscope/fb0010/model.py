"""FB0010 exterior, in millimetres with the objective seating plane at Z=0."""
from fb0010 import body
from objective_cad import run as export, threaded

M26_PITCH = 25.4 / 36
M26_START = 1.685  # Thread phase of the existing M Plan Apo models.
C_PITCH = 25.4 / 32


def parts():
    for name, finish, shape in body.parts():
        if name == "BeamSplitter":
            shape = threaded(shape, M26_PITCH, M26_START-1.5*M26_PITCH, 5.98, 12.66, 13.11)
        elif name == "CMount":
            # Offset the male ridge by half a pitch from the HY-800B socket.
            z = body.CAMERA_Z
            shape = threaded(shape, C_PITCH, z+0.79-C_PITCH/2, z+3.43, 12.64, 12.17)
        yield name, finish, shape


def run():
    export(parts, "FB0010", diameter=body.BODY_WIDTH, extension=body.CAMERA_Z+4)
