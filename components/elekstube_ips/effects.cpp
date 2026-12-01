// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
#include "effects.h"

#include <cmath>
#include <cstdlib>
#include <cstring>

namespace esphome {
namespace elekstube_ips {

static constexpr uint16_t WIDTH = 135;
static constexpr uint16_t HEIGHT = 240;

static inline uint16_t wire_color(uint16_t r, uint16_t g, uint16_t b) {
  const uint16_t color = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3);
  return static_cast<uint16_t>((color >> 8) | (color << 8));
}

// level is 0 to 256.
static inline uint16_t scaled(const Rgb &color, uint16_t level) {
  return wire_color((color.r * level) >> 8, (color.g * level) >> 8, (color.b * level) >> 8);
}

static void fill_rows_from_first(uint16_t *strip, uint16_t rows) {
  for (uint16_t row = 1; row < rows; row++) {
    memcpy(strip + row * WIDTH, strip, WIDTH * sizeof(uint16_t));
  }
}

void render_sweep_line(const EffectFrame &frame, uint16_t *line) {
  // A flat band with soft edges: only the edges change as it moves, which keeps transfers short.
  static constexpr int32_t HALF_BAND = 110;
  static constexpr int32_t EDGE = 50;
  static constexpr uint32_t PIXELS_PER_SECOND = 400;
  const int32_t travel = TUBE_CANVAS_PIXELS + 2 * HALF_BAND;
  const int32_t position =
      static_cast<int32_t>(static_cast<uint64_t>(frame.elapsed_ms) * PIXELS_PER_SECOND / 1000 % travel) - HALF_BAND;
  const int32_t tube_left = tube_canvas_left(frame.tube);
  for (uint16_t x = 0; x < WIDTH; x++) {
    const int32_t inside = HALF_BAND - abs(tube_left + x - position);
    const uint16_t level = inside <= 0 ? 0 : inside >= EDGE ? 256 : inside * 256 / EDGE;
    line[x] = scaled(frame.color, (level * frame.dim) >> 8);
  }
}

float pulse_brightness(uint32_t elapsed_ms) {
  static constexpr uint32_t PERIOD_MS = 1600;
  static constexpr float TWO_PI = 6.2831853f;
  const float phase = static_cast<float>(elapsed_ms % PERIOD_MS) / PERIOD_MS;
  return (1.0f - cosf(TWO_PI * phase)) / 2.0f;
}

static void render_pulse(const EffectFrame &frame, uint16_t *strip, uint16_t rows) {
  // Pixel values are gamma encoded: without the exponent the light would change in visible steps near black.
  const uint16_t level = static_cast<uint16_t>(256.0f * powf(pulse_brightness(frame.elapsed_ms), 1.0f / DISPLAY_GAMMA));
  const uint16_t color = scaled(frame.color, (level * frame.dim) >> 8);
  for (uint16_t x = 0; x < WIDTH; x++) {
    strip[x] = color;
  }
  fill_rows_from_first(strip, rows);
}

void render_effect_strip(const EffectFrame &frame, uint16_t *strip, uint16_t first_row, uint16_t rows) {
  switch (frame.effect) {
    case Effect::PULSE:
      render_pulse(frame, strip, rows);
      break;
    default:
      memset(strip, 0, WIDTH * rows * sizeof(uint16_t));
      break;
  }
}

}  // namespace elekstube_ips
}  // namespace esphome
