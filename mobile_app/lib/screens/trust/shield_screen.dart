import 'package:flutter/material.dart';
import '../../services/api_service.dart';
import 'trust_widgets.dart';

/// চাকরি যাচাই (Circular Shield): বিজ্ঞপ্তির লেখা পেস্ট করলে ঝুঁকির লক্ষণ দেখায়।
class ShieldScreen extends StatefulWidget {
  const ShieldScreen({super.key});

  @override
  State<ShieldScreen> createState() => _ShieldScreenState();
}

class _ShieldScreenState extends State<ShieldScreen> {
  final _api = ApiService();
  final _text = TextEditingController();
  final _url = TextEditingController();
  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;

  Future<void> _run() async {
    if (_text.text.trim().length < 5) {
      setState(() => _error = 'বিজ্ঞপ্তির লেখা পেস্ট করুন');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await _api.shieldAnalyze(_text.text.trim(), sourceUrl: _url.text.trim());
      setState(() => _result = r);
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _text.dispose();
    _url.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('চাকরি যাচাই')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('আবেদনের আগে যাচাই, টাকা দেওয়ার আগে নিশ্চিত।',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
          const SizedBox(height: 6),
          const Text('Facebook, WhatsApp বা যেকোনো জায়গা থেকে পাওয়া বিজ্ঞপ্তির লেখা এখানে পেস্ট করুন।',
              style: TextStyle(color: Colors.black54, height: 1.4)),
          const SizedBox(height: 12),
          TextField(
            controller: _text,
            minLines: 6,
            maxLines: 12,
            decoration: const InputDecoration(hintText: 'বিজ্ঞপ্তির লেখা পেস্ট করুন...', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _url,
            keyboardType: TextInputType.url,
            decoration: const InputDecoration(
                labelText: 'আবেদনের লিংক (ঐচ্ছিক)', border: OutlineInputBorder(), prefixIcon: Icon(Icons.link_rounded)),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _loading ? null : _run,
            icon: _loading
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.shield_rounded),
            label: const Text('যাচাই করুন'),
          ),
          if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: const TextStyle(color: Colors.red))),
          if (_result != null) Padding(padding: const EdgeInsets.only(top: 16), child: RiskResultCard(data: _result!)),
        ],
      ),
    );
  }
}
