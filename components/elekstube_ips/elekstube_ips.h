// Copyright (c) 2026 Joseba Egia and Dekatron contributors
// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once

#include <atomic>
#include <cstddef>
#include <cstdint>

#include <string>
#include <vector>

#include <driver/spi_master.h>
#include <freertos/FreeRTOS.h>

#include "animation.h"
#include "store.h"
#include "esphome/components/light/light_state.h"
#include "esphome/components/time/real_time_clock.h"
#include "esphome/core/component.h"
#include "faces_builtin.h"
#include "settings.h"

namespace esphome {
namespace elekstube_ips {

enum DisplayMode : uint8_t {
  MODE_CLOCK = 0,
  MODE_IDENTIFY = 1,
};

// What the clock shows after it starts, until it reaches the time.
enum class StartupStage : uint8_t { BOOT, CONNECTING, SETUP, DONE };

class ElekstubeIps : public Component {
 public:
  void setup() override;
  void loop() override;
  void dump_config() override;
  float get_setup_priority() const override { return setup_priority::HARDWARE; }

  void set_x_offset(uint16_t offset) { this->x_offset_ = offset; }
  void set_y_offset(uint16_t offset) { this->y_offset_ = offset; }
  void set_madctl(uint8_t madctl) { this->madctl_ = madctl; }
  void set_time(time::RealTimeClock *clock) { this->clock_ = clock; }
  void set_leds(light::LightState *leds) { this->leds_ = leds; }

  bool download_store(const char *url);
  std::string store_state() const { return this->store_.state(); }
  Store &store() { return this->store_; }
  Settings &settings() { return this->settings_; }
  // Draws the clock again, for when what it shows may have changed under it, such as a new theme.
  // Safe to call from any task.
  void refresh();
  void set_boot_animation(bool enabled) { this->boot_animation_.store(enabled); }

  void stop_animation() { this->stop_requested_.store(true); }
  std::string animation_state() const;
  void set_transition(size_t transition) { this->transition_.store(static_cast<uint8_t>(transition)); }
  // Starts a countdown, or cancels the one that is running.
  void toggle_countdown(int duration_s);
  // Starts a countdown of 1 s to an hour. Returns false when that is not valid or something more urgent plays.
  // It turns the screensaver off.
  bool start_countdown(int duration_s);
  // Stops the countdown, if one is running, and nothing else.
  void stop_countdown();
  // The screensaver plays the screensaver of the theme over and over, over the time, until it is turned off.
  // It cannot be turned on without a theme. Anything more urgent plays over it and it comes back after.
  bool set_screensaver(bool on);
  bool screensaver_on() const { return this->screensaver_on_.load(); }
  // Turns the screensaver off if it is on, for a button press that should only wake the clock. Returns
  // whether it was on.
  bool dismiss_screensaver() { return this->screensaver_on_.exchange(false); }
  // A white pulse on every tube, over any other animation, to confirm something that is about to happen.
  void flash_displays();
  // Returns true if a button press was used to skip the startup, and has no other meaning then.
  bool skip_startup();

  void set_mode(size_t mode);
  void set_hour_24(bool hour_24);
  void set_leading_zero(bool leading_zero);
  void set_displays_on(bool on) { this->displays_on_.store(on); }
  void set_brightness(float percent) { this->brightness_.store(static_cast<uint8_t>(percent)); }
  void set_night_enabled(bool enabled) { this->night_enabled_.store(enabled); }
  void set_night_start(float hour) { this->night_start_.store(static_cast<uint8_t>(hour)); }
  void set_night_end(float hour) { this->night_end_.store(static_cast<uint8_t>(hour)); }
  void set_night_brightness(float percent) { this->night_brightness_.store(static_cast<uint8_t>(percent)); }
  // Whether the night brightness applies now, so that the buttons change the brightness that is in use.
  bool is_night() const;

  // The color of the light under a tube in the Theme effect: the main color of the digit it shows, as bright as
  // the screens are. Black for a blank tube or when the screens are off.
  Color theme_led_color(uint8_t tube) const;

  float fps() const { return this->fps_.load(); }
  uint32_t frames_total() const { return this->frames_total_.load(); }
  float free_heap() const;
  float largest_heap_block() const;

 protected:
  static void task_entry_(void *arg);
  void task_loop_();

  bool init_bus_();
  void load_store_();
  void init_panels_();
  void select_(uint8_t tube_mask);
  void transmit_(const void *buffer, size_t bytes);
  void send_command_(uint8_t command, const uint8_t *data = nullptr, size_t length = 0);
  void broadcast_command_(uint8_t command, const uint8_t *data = nullptr, size_t length = 0);
  void send_pixels_(const uint16_t *pixels, size_t count);
  void set_window_(uint16_t first_column = 0, uint16_t last_column = 134, uint16_t first_row = 0,
                   uint16_t last_row = 239);
  bool draw_sweep_tube_(uint8_t tube, uint32_t elapsed_ms);
  bool draw_clip_frame_();
  bool draw_scene_frame_(const ClipInfo &info);
  void draw_scene_patch_(const ScenePatch &patch, const uint8_t *data, uint32_t size, const uint16_t *palette);
  void draw_identify_(uint8_t tube);
  void draw_blank_(uint8_t tube_mask);
  void draw_jpeg_(uint8_t tube_mask, const uint8_t *jpeg, size_t size, uint8_t level_percent = 100,
                  uint16_t *histogram = nullptr);
  void draw_digit_(uint8_t tube, uint8_t digit, bool fade);
  void draw_effect_(uint8_t tube_mask, uint8_t tube, uint32_t elapsed_ms);
  bool draw_animation_frame_(uint32_t elapsed_ms);  // true when something reached the panels
  void update_animation_(int64_t now_ms);
  void begin_animation_(int64_t now_ms);
  bool start_clip_(const char *name, uint32_t duration_ms, int64_t now_ms, bool screensaver = false);
  void update_screensaver_(int64_t now_ms);
  void enter_startup_stage_(StartupStage stage, int64_t now_ms);
  void update_startup_(int64_t now_ms, bool time_valid);
  void draw_setup_screen_();
  void update_setup_client_();
  void update_led_track_();
  void draw_setup_qr_(uint8_t tube, const char *text);
  void draw_setup_icon_(uint8_t tube, const uint8_t *icon, size_t size);
  uint16_t current_dim_() const;
  bool submit_(const AnimationRequest &request);
  void apply_led_event_();
  void update_led_pulse_();
  void render_identify_strip_(uint8_t tube, uint16_t first_row, uint16_t rows);
  static unsigned int jpeg_input_(void *decoder, uint8_t *buffer, unsigned int bytes);
  static unsigned int jpeg_output_(void *decoder, void *bitmap, void *rect);

  bool night_now_(const ESPTime &now) const;
  uint8_t target_brightness_(const ESPTime &now) const;
  void apply_brightness_(uint8_t brightness);
  void draw_clock_(const ESPTime &now, uint8_t skip_mask);
  FaceImage face_image_(uint8_t digit) const;
  uint32_t digit_color_(uint8_t digit);
  void measure_digit_(uint8_t digit, const FaceImage &image);
  void apply_theme_leds_();

  time::RealTimeClock *clock_{nullptr};
  spi_device_handle_t device_{nullptr};
  uint16_t *strip_{nullptr};
  uint8_t *jpeg_pool_{nullptr};
  Store store_;
  Settings settings_;
  uint16_t x_offset_{52};
  uint16_t y_offset_{40};
  uint8_t madctl_{0x08};

  // Written by the main loop and read by the drawing task.
  std::atomic<uint8_t> mode_{MODE_CLOCK};
  std::atomic<bool> hour_24_{true};
  std::atomic<bool> leading_zero_{true};
  std::atomic<bool> displays_on_{true};
  std::atomic<uint8_t> brightness_{100};
  std::atomic<bool> night_enabled_{false};
  std::atomic<uint8_t> night_start_{23};
  std::atomic<uint8_t> night_end_{7};
  std::atomic<uint8_t> night_brightness_{20};
  std::atomic<uint8_t> transition_{0};
  std::atomic<bool> redraw_{true};
  std::atomic<bool> stop_requested_{false};
  std::atomic<bool> skip_startup_requested_{false};
  std::atomic<bool> boot_animation_{true};
  std::atomic<bool> screensaver_on_{false};
  bool timezone_applied_{false};
  uint32_t store_generation_{0};  // the load of the store that the clock last drew
  bool leds_first_run_checked_{false};
  std::atomic<bool> wifi_connected_{false};
  std::atomic<bool> wifi_configured_{false};
  std::atomic<bool> setup_client_joined_{false};
  std::string setup_url_;  // written before setup_client_joined_ becomes true
  uint32_t last_setup_client_check_ms_{0};
  std::atomic<float> fps_{0.0f};
  std::atomic<uint32_t> frames_total_{0};
  portMUX_TYPE request_lock_ = portMUX_INITIALIZER_UNLOCKED;
  AnimationRequest pending_request_;  // guarded by request_lock_
  bool has_pending_request_{false};   // guarded by request_lock_

  // Written by the drawing task and read by the main loop.
  std::atomic<uint8_t> active_priority_{0};  // 0 when no animation is running
  std::atomic<uint8_t> active_effect_{0};
  std::atomic<bool> screensaver_playing_{false};
  std::atomic<uint32_t> active_elapsed_s_{0};
  std::atomic<uint32_t> active_duration_s_{0};
  std::atomic<uint8_t> led_event_{0};
  std::atomic<uint32_t> led_color_{0};
  std::atomic<uint32_t> animation_start_ms32_{0};
  std::atomic<uint32_t> led_values_[6]{};  // the colors of the lights of the scene that is playing
  std::atomic<bool> led_dirty_{false};
  std::atomic<bool> led_track_active_{false};
  std::atomic<StartupStage> startup_stage_{StartupStage::BOOT};

  // Owned by the drawing task.
  int64_t startup_stage_start_ms_{0};
  bool setup_drawn_{false};
  bool setup_qr_shows_url_{false};
  AnimationRequest active_request_;
  bool animation_active_{false};
  int64_t animation_start_ms_{0};
  uint8_t shown_digits_[6]{};
  uint16_t *sweep_lines_{nullptr};
  bool sweep_lines_valid_[6]{};
  uint32_t clip_shown_frames_[6]{};
  uint32_t scene_frames_drawn_{0};
  uint32_t scene_position_{0};  // the frame of the scene to draw next
  uint32_t scene_slowest_us_{0};
  uint8_t applied_brightness_{100};
  std::atomic<uint8_t> shown_brightness_{100};  // applied_brightness_, for the main loop
  std::atomic<uint32_t> tube_colors_[6]{};  // the main color of the digit on each tube, for the Theme effect
  uint32_t digit_colors_[10]{};
  uint16_t digit_colors_known_{0};  // a bit for each digit whose color is in digit_colors_
  uint32_t digit_colors_generation_{0};  // the load of the store they were measured in
  uint16_t *histogram_{nullptr};  // the colors of the digit being measured, 3 bits a channel
  bool panels_powered_{true};

  // Owned by the main loop.
  light::LightState *leds_{nullptr};
  uint32_t last_led_pulse_ms_{0};
  bool leds_saved_{false};
  bool saved_leds_on_{false};
  float saved_leds_brightness_{1.0f};
  float saved_leds_rgb_[3]{1.0f, 1.0f, 1.0f};
  std::string saved_leds_effect_{"None"};
};

}  // namespace elekstube_ips
}  // namespace esphome
