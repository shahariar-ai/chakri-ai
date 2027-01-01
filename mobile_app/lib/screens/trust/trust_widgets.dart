import 'package:flutter/material.dart';
import 'package:url_launcher/url_launcher.dart';

/// ঝুঁকির রঙ: verdict অনুযায়ী
Color verdictColor(String verdict) {
  switch (verdict) {
    case 'high_risk':
      return const Color(0xFFE5383B);
    case 'caution':
      return const Color(0xFFF59E0B);
    default:
      return const Color(0xFF16A34A);
  }
}

IconData verdictIcon(String verdict) {
  switch (verdict) {
    case 'high_risk':
      return Icons.gpp_bad_rounded;
    case 'caution':
      return Icons.warning_amber_rounded;
    default:
      return Icons.shield_outlined;
  }
}

Future<void> openLink(String url) async {
  final uri = Uri.tryParse(url);
  if (uri != null) await launchUrl(uri, mode: LaunchMode.externalApplication);
}

/// শিল্ড/সেফটি চেকের ফলাফল কার্ড (risk_score, verdict_label, flags, verify steps)
class RiskResultCard extends StatelessWidget {
  final Map<String, dynamic> data;
  const RiskResultCard({super.key, required this.data});

  @override
  Widget build(BuildContext context) {
    final verdict = (data['verdict'] ?? '') as String;
    final color = verdictColor(verdict);
    final flags = (data['flags'] as List? ?? []).cast<Map<String, dynamic>>();
    final steps = (data['verify_steps'] as List? ?? []).cast<Map<String, dynamic>>();
    final checklist = (data['checklist'] as List? ?? []).cast<String>();
    final verifyLink = data['verify_link'] as String?;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            gradient: LinearGradient(colors: [color, color.withValues(alpha: 0.75)]),
            borderRadius: BorderRadius.circular(18),
            boxShadow: [BoxShadow(color: color.withValues(alpha: 0.35), blurRadius: 18, offset: const Offset(0, 8))],
          ),
          child: Row(
            children: [
              Icon(verdictIcon(verdict), color: Colors.white, size: 44),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('ঝুঁকির স্কোর: ${data['risk_score']}/100',
                        style: const TextStyle(color: Colors.white70, fontSize: 13)),
                    const SizedBox(height: 4),
                    Text(data['verdict_label'] ?? '',
                        style: const TextStyle(color: Colors.white, fontSize: 16, fontWeight: FontWeight.bold, height: 1.3)),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 14),
        if (flags.isEmpty)
          const Text('কোনো লাল পতাকা পাওয়া যায়নি।', style: TextStyle(color: Colors.black54)),
        for (final f in flags)
          Card(
            elevation: 0,
            color: Colors.white,
            shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14), side: BorderSide(color: verdictColor(f['level'] == 'high' ? 'high_risk' : 'caution').withValues(alpha: 0.4))),
            child: ListTile(
              leading: Icon(f['level'] == 'high' ? Icons.flag_rounded : Icons.flag_outlined,
                  color: verdictColor(f['level'] == 'high' ? 'high_risk' : 'caution')),
              title: Text(f['message'] ?? '', style: const TextStyle(fontSize: 14, height: 1.35)),
              subtitle: f['evidence'] == null ? null : Text('পাওয়া গেছে: ${f['evidence']}', style: const TextStyle(fontSize: 12)),
            ),
          ),
        if (steps.isNotEmpty) ...[
          const SizedBox(height: 10),
          const Text('যাচাই করবেন যেভাবে', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
          for (final s in steps)
            ListTile(
              dense: true,
              contentPadding: EdgeInsets.zero,
              leading: const Icon(Icons.check_circle_outline_rounded, size: 20),
              title: Text(s['text'] ?? '', style: const TextStyle(fontSize: 13.5)),
              trailing: s['link'] == null ? null : const Icon(Icons.open_in_new_rounded, size: 18),
              onTap: s['link'] == null ? null : () => openLink(s['link'] as String),
            ),
        ],
        if (checklist.isNotEmpty) ...[
          const SizedBox(height: 10),
          const Text('টাকা দেওয়ার আগে চেকলিস্ট', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
          for (final c in checklist)
            ListTile(
                dense: true,
                contentPadding: EdgeInsets.zero,
                leading: const Icon(Icons.checklist_rounded, size: 20),
                title: Text(c, style: const TextStyle(fontSize: 13.5))),
        ],
        if (verifyLink != null)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: FilledButton.icon(
              onPressed: () => openLink(verifyLink),
              icon: const Icon(Icons.verified_user_outlined),
              label: const Text('এজেন্সির লাইসেন্স যাচাই করুন (oep.gov.bd)'),
            ),
          ),
        const SizedBox(height: 8),
        Text((data['verify_note'] ?? '') as String, style: const TextStyle(fontSize: 12, color: Colors.black54)),
        const SizedBox(height: 4),
        Text((data['disclaimer'] ?? '') as String, style: const TextStyle(fontSize: 12, color: Colors.black54)),
      ],
    );
  }
}
