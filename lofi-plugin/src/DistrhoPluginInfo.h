#pragma once

#define DISTRHO_PLUGIN_BRAND   "Lofi Filter"
#define DISTRHO_PLUGIN_NAME    "Lofi Filter"
#define DISTRHO_PLUGIN_URI     "https://github.com/jsamsoncraneae/digital-flow/lofi-plugin"
#define DISTRHO_PLUGIN_CLAP_ID "io.github.digital-flow.lofi-filter"

#define DISTRHO_PLUGIN_BRAND_ID  LoFi
#define DISTRHO_PLUGIN_UNIQUE_ID LfRk

#define DISTRHO_PLUGIN_HAS_UI        1
#define DISTRHO_PLUGIN_IS_RT_SAFE    1
#define DISTRHO_PLUGIN_NUM_INPUTS    2
#define DISTRHO_PLUGIN_NUM_OUTPUTS   2
#define DISTRHO_PLUGIN_WANT_PROGRAMS 1
#define DISTRHO_PLUGIN_WANT_STATE    0
#define DISTRHO_PLUGIN_WANT_LATENCY  1
#define DISTRHO_PLUGIN_WANT_TIMEPOS  1

#define DISTRHO_PLUGIN_VST3_CATEGORIES "Fx|Distortion|Guitar|Stereo"
#define DISTRHO_PLUGIN_CLAP_FEATURES   "audio-effect", "distortion", "multi-effects", "stereo"

#define DISTRHO_UI_USE_NANOVG      1
#define DISTRHO_UI_USER_RESIZABLE  1
#define DISTRHO_UI_FILE_BROWSER    0
#define DISTRHO_UI_DEFAULT_WIDTH   1180
#define DISTRHO_UI_DEFAULT_HEIGHT  866
