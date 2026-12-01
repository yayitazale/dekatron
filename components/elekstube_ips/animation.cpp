// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
#include "animation.h"

#include <cstring>

namespace esphome {
namespace elekstube_ips {

const char *effect_name(Effect effect) {
  switch (effect) {
    case Effect::SWEEP:
      return "sweep";
    case Effect::PULSE:
      return "pulse";
    case Effect::COUNTDOWN:
      return "countdown";
    case Effect::CLIP:
      return "clip";
    default:
      return "none";
  }
}

static int hex_value(char c) {
  if (c >= '0' && c <= '9') {
    return c - '0';
  }
  if (c >= 'a' && c <= 'f') {
    return c - 'a' + 10;
  }
  if (c >= 'A' && c <= 'F') {
    return c - 'A' + 10;
  }
  return -1;
}

bool parse_color(const char *text, Rgb *color) {
  if (text[0] != '#' || strlen(text) != 7) {
    return false;
  }
  uint8_t channels[3];
  for (uint8_t channel = 0; channel < 3; channel++) {
    const int high = hex_value(text[1 + channel * 2]);
    const int low = hex_value(text[2 + channel * 2]);
    if (high < 0 || low < 0) {
      return false;
    }
    channels[channel] = static_cast<uint8_t>(high * 16 + low);
  }
  *color = {channels[0], channels[1], channels[2]};
  return true;
}

}  // namespace elekstube_ips
}  // namespace esphome
