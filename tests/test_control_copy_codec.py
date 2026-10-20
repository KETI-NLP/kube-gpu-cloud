"""Explicit canonical base64 only for new mode; legacy hex unchanged."""

import base64
from copy import deepcopy

import pytest
from gpu_platform_evidence import runtime_gsp_diagnostic as gsp
from test_rm_control_copy_decode import material


def test_new_fixed_shape_lossless_codec_and_legacy_mode_bytes_unchanged():
    frames = material()["frames"]
    value = gsp.encode_frames(gsp.CONTROL_COPY_MODE, frames)
    assert gsp.decode_frames(gsp.CONTROL_COPY_MODE, value) == frames
    assert len(frames) == 27 and sum(map(len, frames)) == 379536
    for mode in gsp.CHUNK_MODES - {gsp.CONTROL_COPY_MODE}:
        old = tuple(bytes(n) for n in gsp.frame_sizes(mode))
        assert gsp.encode_frames(mode, old) == [f.hex() for f in old]
        assert gsp.decode_frames(mode, [f.hex() for f in old]) == old


@pytest.mark.parametrize(
    "fault",
    ["hex", "unpadded", "extra-pad", "space", "wrong-count", "wrong-type", "urlsafe", "pad-bits"],
)
def test_wrong_or_noncanonical_encoding_not_guessed_or_repaired(fault):
    frames = material()["frames"]
    encoded = deepcopy(gsp.encode_frames(gsp.CONTROL_COPY_MODE, frames))
    if fault == "hex":
        encoded = [f.hex() for f in frames]
    elif fault == "unpadded":
        encoded[0] = encoded[0].rstrip("=")
    elif fault == "extra-pad":
        encoded[0] += "="
    elif fault == "space":
        encoded[0] = " " + encoded[0][1:]
    elif fault == "wrong-count":
        encoded.pop()
    elif fault == "wrong-type":
        encoded[0] = True
    elif fault == "urlsafe":
        encoded[0] = "_" + encoded[0][1:]
    elif fault == "pad-bits":
        # Last 112-byte native header has two padding chars, forbid aliases
        # that decode to the same bytes but would change signed record bytes.
        value = bytearray(frames[0])
        value[-1] = 0
        encoded[0] = base64.b64encode(value).decode()
        encoded[0] = encoded[0][:-3] + "B=="
    with pytest.raises(ValueError):
        gsp.decode_frames(gsp.CONTROL_COPY_MODE, encoded)


def test_legacy_decoder_rejects_base64_and_never_switches_on_data_shape():
    mode = gsp.CLIENT_CONTEXT_MODE
    old = tuple(bytes(n) for n in gsp.frame_sizes(mode))
    with pytest.raises(ValueError):
        gsp.decode_frames(mode, [base64.b64encode(f).decode() for f in old])
