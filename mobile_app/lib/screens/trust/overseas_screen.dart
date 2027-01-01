import 'package:flutter/material.dart';
import '../../services/api_service.dart';
import 'trust_widgets.dart';

/// বিদেশে চাকরির সেফটি চেক: এজেন্সি/অফারের লাল পতাকা + oep.gov.bd যাচাইয়ের গাইড।
class OverseasScreen extends StatefulWidget {
  const OverseasScreen({super.key});

  @override
  State<OverseasScreen> createState() => _OverseasScreenState();
}

class _OverseasScreenState extends State<OverseasScreen> {
  final _api = ApiService();
  final _agency = TextEditingController();
  final _rl = TextEditingController();
  final _country = TextEditingController();
  final _text = TextEditingController();
  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;

  Future<void> _run() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final r = await _api.overseasCheck(
          agencyName: _agency.text.trim(), rlNumber: _rl.text.trim(), text: _text.text.trim(), country: _country.text.trim());
      setState(() => _result = r);
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _agency.dispose();
    _rl.dispose();
    _country.dispose();
    _text.dispose();
    super.dispose();
  }

  Widget _field(TextEditingController c, String label, {int lines = 1}) => Padding(
        padding: const EdgeInsets.only(bottom: 10),
        child: TextField(
          controller: c,
          minLines: lines,
          maxLines: lines == 1 ? 1 : 8,
          decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
        ),
      );

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('বিদেশে চাকরির সেফটি চেক')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('বিদেশে যাওয়ার জন্য টাকা দেওয়ার আগে একবার দেখে নিন।',
              style: TextStyle(fontSize: 15, fontWeight: FontWeight.w600)),
          const SizedBox(height: 12),
          _field(_agency, 'এজেন্সির নাম'),
          _field(_rl, 'RL (লাইসেন্স) নম্বর, যেমন RL-1234'),
          _field(_country, 'দেশ'),
          _field(_text, 'অফার/ডিমান্ড লেটার বা মেসেজের লেখা (পেস্ট করুন)', lines: 5),
          FilledButton.icon(
            onPressed: _loading ? null : _run,
            icon: _loading
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.flight_takeoff_rounded),
            label: const Text('যাচাই করুন'),
          ),
          if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: const TextStyle(color: Colors.red))),
          if (_result != null) Padding(padding: const EdgeInsets.only(top: 16), child: RiskResultCard(data: _result!)),
        ],
      ),
    );
  }
}
