"""Perspective and 3D drawing for picogame

The `picogame3d` module draws pseudo-3D views into a :py:class:`picogame.Canvas`,
including a `picogame.StripDraw` view: a perspective floor (`mode7`), a racing
road (`road_edges` and `road`) and grid-map wall rays (`raycast`, textured by
`tcolumns`). `project` batch-projects 3D points, and `project_mesh` projects,
culls and sorts a whole triangle mesh, for :py:class:`picogame.Triangles` and
:py:meth:`picogame.Canvas.fill_triangles`.

These are low-level interfaces. The ``picogame_mode7``, ``picogame_road`` and
``picogame_ray`` helper libraries compute their inputs from camera parameters."""

from __future__ import annotations

from typing import Optional

import picogame
from circuitpython_typing import ReadableBuffer, WriteableBuffer

FLOAT: int
"""``1`` when `project` uses hardware floating point (its buffers are
``float32``), ``0`` when it uses signed 16.16 fixed-point ``int32``."""

def mode7(
    canvas: picogame.Canvas,
    texture: picogame.Bitmap,
    horizon: int,
    y_off: int,
    z: int,
    rx0: int,
    ry0: int,
    rsx: int,
    rsy: int,
    cam_x: int,
    cam_y: int,
    up: bool = False,
) -> None:
    """Fill rows of ``canvas`` below ``horizon``, or above it when ``up`` is true,
    with a perspective projection of ``texture``. The ``picogame_mode7`` helper
    computes the camera terms from an angle, position and field of view.

    :param picogame.Canvas canvas: surface to draw into
    :param picogame.Bitmap texture: texture whose width and height are powers of two
    :param int horizon: first canvas row to fill
    :param int y_off: vertical offset of the projection, in rows
    :param int z: camera height (signed 16.16 fixed-point)
    :param int rx0: ray x at the left column (signed 16.16 fixed-point)
    :param int ry0: ray y at the left column (signed 16.16 fixed-point)
    :param int rsx: per-column ray step x (signed 16.16 fixed-point)
    :param int rsy: per-column ray step y (signed 16.16 fixed-point)
    :param int cam_x: camera x position (signed 16.16 fixed-point)
    :param int cam_y: camera y position (signed 16.16 fixed-point)
    :param bool up: draw a ceiling above ``horizon`` instead of a floor below it;
        ``z`` then sets the height of the ceiling above the camera"""
    ...

def road(
    canvas: picogame.Canvas,
    ri0: int,
    tab: ReadableBuffer,
    rl: ReadableBuffer,
    rr: ReadableBuffer,
    d05_q8: int,
    d07_q8: int,
    colors: ReadableBuffer,
) -> None:
    """Draw one racing-road strip into ``canvas`` from precomputed tables. A
    low-level interface used by the ``picogame_road`` helper, which builds the tables.

    :param picogame.Canvas canvas: surface to draw into
    :param int ri0: road-table row of the canvas's row 0; negative values
        are sky rows
    :param ~circuitpython_typing.ReadableBuffer tab: ``int16`` rows of
        ``edge_w``, ``dash_hw``, ``wb05_q8``, ``wb07_q8``, ``flags``
    :param ~circuitpython_typing.ReadableBuffer rl: ``int16`` per-row left
        edges, as computed by :py:func:`road_edges`
    :param ~circuitpython_typing.ReadableBuffer rr: ``int16`` per-row right
        edges
    :param int d05_q8: scroll phase (Q8 fixed-point)
    :param int d07_q8: scroll phase (Q8 fixed-point)
    :param ~circuitpython_typing.ReadableBuffer colors: six ``uint16`` colors,
        in order: sky, road a, road b, rumble a, rumble b, dash"""
    ...

def project(
    cam: ReadableBuffer,
    pts: ReadableBuffer,
    n: int,
    out_sx: WriteableBuffer,
    out_sy: WriteableBuffer,
) -> None:
    """Batch-project ``n`` 3D world points to screen coordinates.

    When :py:data:`FLOAT` is ``1``, ``cam`` and ``pts`` hold ``float32`` elements;
    otherwise they hold signed 16.16 fixed-point ``int32`` elements.

    :param ~circuitpython_typing.ReadableBuffer cam: 15 camera parameters, in order:
        eye x/y/z, right x/z (the camera cannot roll, so right has no y
        component), up x/y/z, forward x/y/z, focal length, screen center x/y,
        near-plane distance
    :param ~circuitpython_typing.ReadableBuffer pts: ``3 * n`` world coordinates
        (x, y, z per point)
    :param int n: number of points; limited to what ``pts``, ``out_sx`` and
        ``out_sy`` hold
    :param ~circuitpython_typing.WriteableBuffer out_sx: at least ``n`` ``int16``
        values; receives screen x, or the sentinel ``-32768`` for a point behind
        the near plane
    :param ~circuitpython_typing.WriteableBuffer out_sy: at least ``n`` ``int16``
        values; receives screen y, or ``-32768`` for a point behind the near plane"""
    ...

def project_mesh(
    cam: ReadableBuffer,
    pts: ReadableBuffer,
    n: int,
    colors: ReadableBuffer,
    out_verts: WriteableBuffer,
    out_colors: WriteableBuffer,
    scratch: WriteableBuffer,
    indices: ReadableBuffer,
) -> int:
    """Project a triangle mesh and prepare it for :py:meth:`picogame.Canvas.fill_triangles`
    or :py:class:`picogame.Triangles`.

    Triangles that cross the near plane or face away from the camera are dropped. The rest
    are written far to near, so drawing them in order hides the parts behind. ``cam`` and
    ``pts`` use the same element types as `project`.

    :param ~circuitpython_typing.ReadableBuffer cam: 15 camera parameters, as for
        `project`
    :param ~circuitpython_typing.ReadableBuffer pts: world coordinates, x, y, z per point
    :param int n: number of triangles
    :param ~circuitpython_typing.ReadableBuffer colors: ``n`` ``uint16`` colors, one per triangle
    :param ~circuitpython_typing.WriteableBuffer out_verts: ``int16`` screen coordinates, six
        per output triangle. It may hold fewer than ``n`` triangles, because only the ones
        facing the camera are written
    :param ~circuitpython_typing.WriteableBuffer out_colors: ``uint16`` colors, one per output
        triangle
    :param ~circuitpython_typing.WriteableBuffer scratch: working space: 8 bytes per output
        triangle plus 8 bytes per point
    :param ~circuitpython_typing.ReadableBuffer indices: ``uint16`` point indices, three per
        triangle; each point is projected once, however many triangles share it
    :return: the number of triangles written
    :raises ValueError: if a buffer is too small, including when more triangles face the
        camera than ``out_verts`` or ``out_colors`` can hold, or if an index is past the
        last point"""
    ...

def raycast(
    map: ReadableBuffer,
    mw: int,
    mh: int,
    posx: int,
    posy: int,
    lrx: int,
    lry: int,
    srx: int,
    sry: int,
    sh: int,
    stride: int,
    ncols: int,
    wcolors: ReadableBuffer,
    top: WriteableBuffer,
    bot: WriteableBuffer,
    col: WriteableBuffer,
    dist: WriteableBuffer,
    runs: Optional[WriteableBuffer] = None,
    wallx: Optional[WriteableBuffer] = None,
) -> Optional[int]:
    """Cast one frame of wall-finding rays across the screen columns of a
    grid-map view. A low-level interface used by the ``picogame_ray`` helper,
    which computes these inputs.

    All fixed-point arguments are signed 16.16 integers.

    :param ~circuitpython_typing.ReadableBuffer map: at least ``mw * mh`` wall-type
        bytes, row-major; 0 is empty
    :param int mw: map width in cells
    :param int mh: map height in cells
    :param int posx: camera x position (fixed-point)
    :param int posy: camera y position (fixed-point)
    :param int lrx: x of the column-0 ray direction (fixed-point)
    :param int lry: y of the column-0 ray direction (fixed-point)
    :param int srx: per-column ray step x (fixed-point)
    :param int sry: per-column ray step y (fixed-point)
    :param int sh: screen height in pixels
    :param int stride: pixel width of one column
    :param int ncols: number of columns to cast; limited to what the output
        buffers hold
    :param ~circuitpython_typing.ReadableBuffer wcolors: two ``uint16`` colors per
        wall type: near face at ``[type * 2]``, side face at ``[type * 2 + 1]``;
        at least types 0 and 1, and an unknown type uses type 1
    :param ~circuitpython_typing.WriteableBuffer top: at least ``ncols`` ``uint16``
        values; receives each column's wall top row
    :param ~circuitpython_typing.WriteableBuffer bot: at least ``ncols`` ``uint16``
        values; receives each column's wall bottom row
    :param ~circuitpython_typing.WriteableBuffer col: at least ``ncols`` ``uint16``
        values; receives each column's wall color
    :param ~circuitpython_typing.WriteableBuffer dist: at least ``ncols`` ``int32``
        values; receives each column's perpendicular distance (fixed-point)
    :param ~circuitpython_typing.WriteableBuffer runs: optional; at least
        ``5 * ncols`` ``uint16`` values, laid out as five ``ncols``-long planes
        (x0s, x1s, tops, bots, colors). When given, adjacent equal columns are
        merged into wall runs suitable for :py:meth:`picogame.Canvas.vspans` and the
        run count is returned; otherwise `None` is returned.
    :param ~circuitpython_typing.WriteableBuffer wallx: optional; at least ``ncols``
        ``uint16`` values; receives where along the wall face each ray landed, as a
        16.16 fraction of one cell. This is the texture coordinate `tcolumns` needs,
        already mirrored so that a texture reads the same way round on every face."""
    ...

def tcolumns(
    canvas: picogame.Canvas,
    dists: ReadableBuffer,
    wallx: ReadableBuffer,
    kinds: ReadableBuffer,
    n: int,
    texture: picogame.Bitmap,
    colormap: ReadableBuffer,
    sh: int,
    stride: int = 1,
    tex_cols: int = 64,
    nlights: int = 32,
    light_shift: int = 15,
    x_off: int = 0,
    y_off: int = 0,
    mode: int = 0,
    tex_id: int = 0,
) -> None:
    """Paint the textured wall columns of one `raycast` frame into ``canvas``.

    Column ``i`` is ``stride`` pixels wide at ``i * stride + x_off``. Its height comes
    from ``dists``, not from the clipped ``top`` and ``bot`` of `raycast`, so a wall does
    not stretch when the camera is close to it.

    :param picogame.Canvas canvas: surface to draw into
    :param ~circuitpython_typing.ReadableBuffer dists: ``n`` ``int32`` distances, the
        ``dist`` output of `raycast`
    :param ~circuitpython_typing.ReadableBuffer wallx: ``n`` ``uint16`` texture
        coordinates, the ``wallx`` output of `raycast`
    :param ~circuitpython_typing.ReadableBuffer kinds: ``n`` ``uint16`` values of
        ``type * 2 + side``: the ``col`` output of `raycast` given ``wcolors`` that map
        every entry to its own index. Type 0 draws nothing
    :param int n: number of columns; limited to what the buffers hold
    :param picogame.Bitmap texture: PAL8 bitmap with a palette, stored transposed: row
        ``r`` holds texture column ``r``. Its width is the texels per column, and wall
        type ``t`` uses rows from ``(t - 1) * tex_cols``. Width and ``tex_cols`` must be
        powers of two
    :param ~circuitpython_typing.ReadableBuffer colormap: ``nlights * 256`` bytes; a
        texel ``v`` at light level ``l`` is drawn as ``palette[colormap[l * 256 + v]]``,
        so every value must be a valid palette index
    :param int sh: screen height given to `raycast`
    :param int stride: pixel width of one column
    :param int tex_cols: texture columns per wall type
    :param int nlights: light levels in ``colormap``
    :param int light_shift: the light level is ``(distance >> light_shift) + side``,
        at most ``nlights - 1``
    :param int x_off: added to every column x
    :param int y_off: added to every column y; for a `picogame.StripDraw` view, the
        negated strip origin
    :param int mode: ``1`` draws step risers instead of walls: the face of a raised
        floor cell standing on the floor line, as high as the cell type in eighths of a cell
    :param int tex_id: texture of the risers in the atlas"""
    ...

def road_edges(
    rl: WriteableBuffer,
    rr: WriteableBuffer,
    hw: ReadableBuffer,
    n: int,
    cx0: int,
    dist: int,
    cfg: ReadableBuffer,
) -> None:
    """Compute one racing-road frame's left and right edge columns. A low-level
    interface used by the ``picogame_road`` helper, which packs these inputs.

    Walks ``n`` screen rows bottom-up, accumulating the road curve, and writes the
    edge x coordinates into ``rl`` and ``rr``.

    :param ~circuitpython_typing.WriteableBuffer rl: at least ``n`` ``int16`` values;
        receives the left edge per row
    :param ~circuitpython_typing.WriteableBuffer rr: at least ``n`` ``int16`` values;
        receives the right edge per row
    :param ~circuitpython_typing.ReadableBuffer hw: at least ``n`` ``int32`` per-row
        half-widths (signed 16.16 fixed-point)
    :param int n: number of rows to compute
    :param int cx0: screen center x including lateral offset (signed 16.16 fixed-point)
    :param int dist: integer world distance
    :param ~circuitpython_typing.ReadableBuffer cfg: seven ``int32`` curve parameters,
        in order: ``f1_q20``, ``f2_q20``, ``amp1k_q16``, ``amp2k_q16``, ``world_step``,
        ``curve_step``, ``d_row_off``"""
    ...
