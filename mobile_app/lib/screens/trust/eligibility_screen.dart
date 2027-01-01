import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../../services/api_service.dart';
import 'trust_widgets.dart';

/// যোগ্যতা ইঞ্জিন: প্রোফাইল একবার দিন (ফোনে সেভ থাকে), সার্কুলারের লেখা দিলে শর্ত পড়ে বলে দেয় আবেদন করা যাবে কিনা।
class EligibilityScreen extends StatefulWidget {
  const EligibilityScreen({super.key});

  @override
  State<EligibilityScreen> createState() => _EligibilityScreenState();
}

const _eduLabels = {
  'ssc': 'এসএসসি/সমমান',
  'hsc': 'এইচএসসি/সমমান',
  'diploma': 'ডিপ্লোমা',
  'honours': 'স্নাতক',
  'masters': 'স্নাতকোত্তর',
};
const _quotaLabels = {
  'general': 'সাধারণ',
  'freedom_fighter': 'মুক্তিযোদ্ধা সন্তান',
  'disabled': 'প্রতিবন্ধী',
  'ethnic_minority': 'ক্ষুদ্র নৃগোষ্ঠী',
};

class _EligibilityScreenState extends State<EligibilityScreen> {
  final _api = ApiService();
  final _circular = TextEditingController();
  final _cgpa = TextEditingController();
  DateTime? _dob;
  String _edu = 'honours';
  String _quota = 'general';
  String _gender = 'male';
  bool _loading = false;
  String? _error;
  Map<String, dynamic>? _result;
  Map<String, dynamic>? _cond;

  @override
  void initState() {
    super.initState();
    _loadProfile();
  }

  Future<void> _loadProfile() async {
    final p = await SharedPreferences.getInstance();
    final dob = p.getString('elig_dob');
    setState(() {
      _dob = dob == null ? null : DateTime.tryParse(dob);
      _edu = p.getString('elig_edu') ?? _edu;
      _quota = p.getString('elig_quota') ?? _quota;
      _gender = p.getString('elig_gender') ?? _gender;
      _cgpa.text = p.getString('elig_cgpa') ?? '';
    });
  }

  Future<void> _saveProfile() async {
    final p = await SharedPreferences.getInstance();
    if (_dob != null) await p.setString('elig_dob', _dob!.toIso8601String().substring(0, 10));
    await p.setString('elig_edu', _edu);
    await p.setString('elig_quota', _quota);
    await p.setString('elig_gender', _gender);
    await p.setString('elig_cgpa', _cgpa.text);
  }

  String _fmt(DateTime d) => d.toIso8601String().substring(0, 10);

  Future<void> _pickDob() async {
    final d = await showDatePicker(
      context: context,
      initialDate: _dob ?? DateTime(2000, 1, 1),
      firstDate: DateTime(1955),
      lastDate: DateTime.now(),
    );
    if (d != null) setState(() => _dob = d);
  }

  Future<void> _run() async {
    if (_dob == null) {
      setState(() => _error = 'জন্মতারিখ দিন');
      return;
    }
    if (_circular.text.trim().length < 20) {
      setState(() => _error = 'সার্কুলারের লেখা পেস্ট করুন');
      return;
    }
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      await _saveProfile();
      final ex = await _api.eligibilityExtract(_circular.text.trim());
      final cond = <String, dynamic>{
        if (ex['max_age'] != null) 'max_age': ex['max_age'],
        if (ex['min_education'] != null) 'min_education': ex['min_education'],
        if (ex['min_cgpa'] != null) 'min_cgpa': ex['min_cgpa'],
        if (ex['gender'] != null) 'gender': ex['gender'],
        if (ex['min_experience_years'] != null) 'min_experience_years': ex['min_experience_years'],
        if (ex['deadline'] != null) 'deadline': ex['deadline'],
      };
      final profile = <String, dynamic>{
        'dob': _fmt(_dob!),
        'education_level': _edu,
        'quota': _quota,
        'gender': _gender,
        if (double.tryParse(_cgpa.text.trim()) != null) 'cgpa': double.parse(_cgpa.text.trim()),
      };
      final r = await _api.eligibilityCheck(profile, cond);
      setState(() {
        _cond = ex;
        _result = r;
      });
    } catch (e) {
      setState(() => _error = e.toString().replaceFirst('Exception: ', ''));
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  @override
  void dispose() {
    _circular.dispose();
    _cgpa.dispose();
    super.dispose();
  }

  Widget _dropdown(String label, String value, Map<String, String> items, void Function(String) onChanged) {
    return InputDecorator(
      decoration: InputDecoration(labelText: label, border: const OutlineInputBorder()),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: value,
          isExpanded: true,
          isDense: true,
          items: [for (final e in items.entries) DropdownMenuItem(value: e.key, child: Text(e.value))],
          onChanged: (v) {
            if (v != null) onChanged(v);
          },
        ),
      ),
    );
  }

  Color _statusColor(String s) => s == 'eligible'
      ? const Color(0xFF16A34A)
      : s == 'not_eligible'
          ? const Color(0xFFE5383B)
          : const Color(0xFFF59E0B);

  @override
  Widget build(BuildContext context) {
    final r = _result;
    return Scaffold(
      appBar: AppBar(title: const Text('আমি কি আবেদন করতে পারি?')),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text('আপনার প্রোফাইল (একবারই দিন, ফোনে সেভ থাকবে)', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 10),
          OutlinedButton.icon(
            onPressed: _pickDob,
            icon: const Icon(Icons.cake_outlined),
            label: Text(_dob == null ? 'জন্মতারিখ বাছুন' : 'জন্মতারিখ: ${_fmt(_dob!)}'),
          ),
          const SizedBox(height: 10),
          _dropdown('সর্বোচ্চ শিক্ষা', _edu, _eduLabels, (v) => setState(() => _edu = v)),
          const SizedBox(height: 10),
          _dropdown('কোটা', _quota, _quotaLabels, (v) => setState(() => _quota = v)),
          const SizedBox(height: 10),
          SegmentedButton<String>(
            segments: const [
              ButtonSegment(value: 'male', label: Text('পুরুষ')),
              ButtonSegment(value: 'female', label: Text('নারী')),
              ButtonSegment(value: 'other', label: Text('অন্যান্য')),
            ],
            selected: {_gender},
            onSelectionChanged: (s) => setState(() => _gender = s.first),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _cgpa,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(labelText: 'CGPA (ঐচ্ছিক)', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 18),
          const Text('সার্কুলারের লেখা', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          TextField(
            controller: _circular,
            minLines: 5,
            maxLines: 10,
            decoration: const InputDecoration(hintText: 'বিজ্ঞপ্তির লেখা পেস্ট করুন...', border: OutlineInputBorder()),
          ),
          const SizedBox(height: 12),
          FilledButton.icon(
            onPressed: _loading ? null : _run,
            icon: _loading
                ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white))
                : const Icon(Icons.fact_check_rounded),
            label: const Text('যোগ্যতা দেখুন'),
          ),
          if (_error != null) Padding(padding: const EdgeInsets.only(top: 10), child: Text(_error!, style: const TextStyle(color: Colors.red))),
          if (r != null) ...[
            const SizedBox(height: 16),
            Container(
              padding: const EdgeInsets.all(16),
              decoration: BoxDecoration(color: _statusColor(r['status']), borderRadius: BorderRadius.circular(18)),
              child: Text(r['status_label'] ?? '',
                  style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold)),
            ),
            for (final c in (r['checks'] as List).cast<Map<String, dynamic>>())
              ListTile(
                dense: true,
                leading: Icon(
                  c['status'] == 'pass'
                      ? Icons.check_circle_rounded
                      : c['status'] == 'fail'
                          ? Icons.cancel_rounded
                          : Icons.help_outline_rounded,
                  color: c['status'] == 'pass'
                      ? const Color(0xFF16A34A)
                      : c['status'] == 'fail'
                          ? const Color(0xFFE5383B)
                          : Colors.orange,
                ),
                title: Text(c['message'] ?? '', style: const TextStyle(fontSize: 13.5)),
              ),
            if (r['last_chance'] != null)
              Card(
                color: const Color(0xFFFFF3CD),
                child: ListTile(
                  leading: const Icon(Icons.hourglass_bottom_rounded),
                  title: Text(r['last_chance']['message'] ?? ''),
                ),
              ),
            if (_cond != null && (_cond!['notes'] ?? '').toString().isNotEmpty)
              Padding(
                padding: const EdgeInsets.only(top: 6),
                child: Text('AI যা বুঝেছে: ${_cond!['notes']} (ভুল মনে হলে মূল সার্কুলার দেখুন)',
                    style: const TextStyle(fontSize: 12, color: Colors.black54)),
              ),
            const SizedBox(height: 6),
            Text(r['note'] ?? '', style: const TextStyle(fontSize: 12, color: Colors.black54)),
          ],
        ],
      ),
    );
  }
}
