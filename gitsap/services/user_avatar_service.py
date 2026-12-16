import hashlib
import json
from functools import cache
from pathlib import Path

from gitsap.service import Service


class UserAvatarService(Service):
    """
    A friendly "thumb" avatar drawn as SVG from a seed (a username or team slug).

        result = UserAvatarService.call(seed="santoshkpatro")
        result.value["svg"]   # '<svg ...>...</svg>'
        result.value["etag"]  # changes only when the drawing does

    The drawings are Thumbs by DiceBear (CC0 1.0, public domain), stored in
    gitsap/data/thumbs.json: one rounded shape, and variants for the face
    layout, eyes and mouth. The seed's SHA-256 picks the parts and a small
    tilt and offset for the shape and face, so the same seed always draws the
    same avatar. Everyone is drawn in the brand colour.
    """

    required = ("seed",)
    atomic = False

    DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "thumbs.json"
    # Bump when the drawing changes, so browsers fetch avatars again (see avatar_url).
    VERSION = 5

    # The brand colour (--gitsap-primary) on a light tint of it, with a white face.
    COLOR = "#0F766E"
    BACKGROUND = "#E6F2F1"
    FACE_COLOR = "#FFFFFF"

    # How far (in viewBox units / degrees) the shape and face may move and tilt.
    SHAPE_OFFSET = 4
    SHAPE_ROTATION = 15
    FACE_OFFSET = 10
    FACE_ROTATION = 15

    def execute(self):
        digest = hashlib.sha256(self.seed.encode()).digest()
        data = self.load_data()

        face = self.pick(data["face"]["variants"], digest[1])
        eyes = self.pick(data["eyes"], digest[2]).replace("{color}", self.FACE_COLOR)
        mouth = self.pick(data["mouth"], digest[3]).replace("{color}", self.FACE_COLOR)

        shape = data["shape"]
        face_x, face_y = shape["face"]
        shape_dx, shape_dy, shape_angle = (
            self.spread(digest[4], self.SHAPE_OFFSET),
            self.spread(digest[5], self.SHAPE_OFFSET),
            self.spread(digest[6], self.SHAPE_ROTATION),
        )
        face_dx, face_dy, face_angle = (
            self.spread(digest[7], self.FACE_OFFSET),
            self.spread(digest[8], self.FACE_OFFSET),
            self.spread(digest[9], self.FACE_ROTATION),
        )
        face_center = data["face"]["width"] / 2

        width, height = data["viewBox"]
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" fill="none">'
            f'<rect width="{width}" height="{height}" fill="{self.BACKGROUND}"/>'
            f'<g transform="translate({shape_dx} {shape_dy}) rotate({shape_angle} {shape["width"] / 2:g} {shape["height"] / 2:g})">'
            f'<path d="{shape["path"]}" fill="{self.COLOR}"/>'
            f'<g transform="translate({face_x} {face_y})">'
            f'<g transform="translate({face_dx} {face_dy}) rotate({face_angle} {face_center:g} {face_center:g})">'
            f'<g transform="translate({face["eyes"][0]:g} {face["eyes"][1]:g})">{eyes}</g>'
            f'<g transform="translate({face["mouth"][0]:g} {face["mouth"][1]:g})">{mouth}</g>'
            f"</g></g></g></svg>"
        )
        return {"svg": svg, "etag": f"{self.VERSION}-{digest.hex()[:16]}"}

    def pick(self, variants, byte):
        """One variant from a {name: value} dict, chosen by a hash byte."""
        values = list(variants.values())
        return values[byte % len(values)]

    def spread(self, byte, limit):
        """A whole number from -limit to +limit, chosen by a hash byte."""
        return byte % (2 * limit + 1) - limit

    @staticmethod
    @cache
    def load_data():
        """Read the parts once per process."""
        return json.loads(UserAvatarService.DATA_PATH.read_text())
