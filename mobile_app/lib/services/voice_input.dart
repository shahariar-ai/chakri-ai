import 'package:flutter/foundation.dart';
import 'package:speech_to_text/speech_to_text.dart';

/// ভয়েস ইনপুট (speech_to_text) — Android/iOS-এ চলে; ডেস্কটপ/ওয়েবে বা অনুমতি না পেলে start() false ফেরত দেয়।
class VoiceInput {
  final SpeechToText _stt = SpeechToText();
  bool _ready = false;

  Future<bool> start({
    required String localeId,
    required void Function(String text) onText,
    required VoidCallback onDone,
  }) async {
    try {
      if (!_ready) {
        _ready = await _stt.initialize(
          onStatus: (s) {
            if (s == 'done' || s == 'notListening') onDone();
          },
          onError: (_) => onDone(),
        );
      }
      if (!_ready) return false;
      await _stt.listen(
        localeId: localeId,
        onResult: (r) => onText(r.recognizedWords),
        listenOptions: SpeechListenOptions(partialResults: true, listenMode: ListenMode.dictation),
      );
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<void> stop() async {
    try {
      await _stt.stop();
    } catch (_) {}
  }
}
