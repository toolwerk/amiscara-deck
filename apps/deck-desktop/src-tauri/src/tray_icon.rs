//! The symbol in the tray, drawn in code like `Model/TrayIcon.swift` of the
//! Mac app: four tiles, calm. When an agent waits, the top right tile is amber.
//! The tray of Linux and Windows does not color a picture for its own look,
//! so the calm tiles are a grey that reads on light and on dark.

/// Width and height in pixels.
pub const SIZE: u32 = 32;
/// The 18 points of the Mac symbol on 32 pixels: tiles of 7, gaps of 2 and a
/// border of 1 become 12, 4 and 2.
const ORIGIN: u32 = 2;
const TILE: u32 = 12;
const GAP: u32 = 4;
const RADIUS: f32 = 3.0;
const CALM: [u8; 3] = [0x7F, 0x89, 0x8C];
const AMBER: [u8; 3] = [0xFF, 0x9F, 0x0A];

/// Whether a pixel of a tile (its own coordinates) lies inside the rounded
/// corners; measured at the middle of the pixel.
fn inside(x: u32, y: u32) -> bool {
    let size = TILE as f32;
    let (px, py) = (x as f32 + 0.5, y as f32 + 0.5);
    let cx = px.clamp(RADIUS, size - RADIUS);
    let cy = py.clamp(RADIUS, size - RADIUS);
    (px - cx).powi(2) + (py - cy).powi(2) <= RADIUS * RADIUS
}

/// The picture as RGBA, row by row from the top.
pub fn rgba(waiting: bool) -> Vec<u8> {
    let mut pixels = vec![0u8; (SIZE * SIZE * 4) as usize];
    for row in 0..2 {
        for col in 0..2 {
            let [r, g, b] = if waiting && row == 0 && col == 1 {
                AMBER
            } else {
                CALM
            };
            let (x0, y0) = (ORIGIN + col * (TILE + GAP), ORIGIN + row * (TILE + GAP));
            for y in 0..TILE {
                for x in 0..TILE {
                    if inside(x, y) {
                        let i = (((y0 + y) * SIZE + x0 + x) * 4) as usize;
                        pixels[i..i + 4].copy_from_slice(&[r, g, b, 0xFF]);
                    }
                }
            }
        }
    }
    pixels
}

#[cfg(test)]
mod tests {
    use super::*;

    fn pixel(p: &[u8], x: u32, y: u32) -> [u8; 4] {
        let i = ((y * SIZE + x) * 4) as usize;
        [p[i], p[i + 1], p[i + 2], p[i + 3]]
    }

    /// The middle of a tile: row and column from the top left.
    fn tile(p: &[u8], row: u32, col: u32) -> [u8; 4] {
        let at = |n: u32| ORIGIN + n * (TILE + GAP) + TILE / 2;
        pixel(p, at(col), at(row))
    }

    #[test]
    fn the_top_right_tile_is_amber_only_while_an_agent_waits() {
        let calm = rgba(false);
        let waiting = rgba(true);
        assert_eq!(calm.len(), (SIZE * SIZE * 4) as usize);
        assert_eq!(tile(&calm, 0, 1), [0x7F, 0x89, 0x8C, 0xFF]);
        assert_eq!(tile(&waiting, 0, 1), [0xFF, 0x9F, 0x0A, 0xFF]);
        for (row, col) in [(0, 0), (1, 0), (1, 1)] {
            assert_eq!(tile(&calm, row, col), tile(&waiting, row, col));
            assert_eq!(tile(&waiting, row, col), [0x7F, 0x89, 0x8C, 0xFF]);
        }
    }

    #[test]
    fn gaps_and_corners_stay_clear() {
        let p = rgba(true);
        assert_eq!(pixel(&p, 0, 0), [0; 4], "border");
        assert_eq!(pixel(&p, ORIGIN + TILE + 1, ORIGIN + 5), [0; 4], "gap");
        assert_eq!(pixel(&p, ORIGIN, ORIGIN), [0; 4], "rounded corner");
        assert_eq!(pixel(&p, ORIGIN + 3, ORIGIN)[3], 0xFF, "edge beside it");
        assert_eq!(pixel(&p, SIZE - 1, SIZE - 1), [0; 4], "border");
    }
}
