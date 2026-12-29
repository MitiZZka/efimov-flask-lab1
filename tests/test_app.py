import hashlib

import numpy as np
from PIL import Image

from flaskapp.app import app, add_noise, normalize_html, VERIFY_TOKEN


def test_add_noise_zero_level_keeps_pixels():
    arr = np.zeros((10, 10, 3), dtype=np.uint8)
    arr[..., 0] = 100
    arr[..., 1] = 150
    arr[..., 2] = 200

    img = Image.fromarray(arr)
    out = np.array(add_noise(img, 0))

    assert np.array_equal(out, arr)


def test_add_noise_shape_and_range():
    arr = np.full((20, 30, 3), 128, dtype=np.uint8)
    out = np.array(add_noise(Image.fromarray(arr), 50))

    assert out.shape == arr.shape
    assert out.dtype == np.uint8
    assert out.min() >= 0
    assert out.max() <= 255


def test_normalize_html():
    html = "  <p> A   B </p>\n\n  <p>C</p>  "
    expected = "<p> A B </p>\n<p>C</p>"
    assert normalize_html(html) == expected


def test_verify_hash_header():
    client = app.test_client()
    resp = client.get('/verify')

    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    expected_hash = hashlib.sha256(
        normalize_html(body).encode('utf-8')
    ).hexdigest()

    assert resp.headers.get('X-Verify-Hash') == expected_hash
    assert VERIFY_TOKEN in body