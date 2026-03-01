import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_spacing.dart';
import '../../../core/theme/app_typography.dart';

/// iOS fallback — paste raw SMS for parsing.
///
/// Presented as a feature, not a degraded experience.
/// Large text area with "Parse SMS" button.
class ManualSmsScreen extends StatefulWidget {
  /// Create the manual SMS screen.
  const ManualSmsScreen({super.key});

  @override
  State<ManualSmsScreen> createState() => _ManualSmsScreenState();
}

class _ManualSmsScreenState extends State<ManualSmsScreen> {
  final _controller = TextEditingController();
  bool _isParsing = false;

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  Future<void> _handleParse() async {
    if (_controller.text.trim().isEmpty) return;

    setState(() => _isParsing = true);

    // TODO: Call SMS parse API via provider
    await Future.delayed(const Duration(seconds: 1));

    setState(() => _isParsing = false);

    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('SMS parsed successfully!')),
      );
      _controller.clear();
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      appBar: AppBar(title: const Text('Add SMS')),
      body: Padding(
        padding: const EdgeInsets.all(AppSpacing.lg),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Paste your bank SMS',
              style: AppTypography.displaySmall,
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(
              'Copy a bank SMS message and paste it below. '
              'We\'ll extract the transaction details automatically.',
              style: AppTypography.bodyMedium,
            ),
            const SizedBox(height: AppSpacing.xl),

            // Text area
            Expanded(
              child: Container(
                decoration: BoxDecoration(
                  color: AppColors.surfaceVariant,
                  borderRadius:
                      BorderRadius.circular(AppSpacing.radiusMedium),
                  border: Border.all(color: AppColors.border, width: 0.5),
                ),
                child: TextField(
                  controller: _controller,
                  maxLines: null,
                  expands: true,
                  style: AppTypography.bodyLarge.copyWith(
                    fontFamily: 'JetBrainsMono',
                    fontSize: 14,
                    height: 1.6,
                  ),
                  decoration: InputDecoration(
                    hintText:
                        'Rs.2500.00 debited from A/c **1234 on '
                        '15-01-25 to VPA swiggy@icici...',
                    hintStyle: AppTypography.bodyMedium.copyWith(
                      color: AppColors.textTertiary,
                    ),
                    border: InputBorder.none,
                    contentPadding: const EdgeInsets.all(AppSpacing.lg),
                  ),
                ),
              ),
            ),
            const SizedBox(height: AppSpacing.lg),

            // Parse button
            SizedBox(
              width: double.infinity,
              height: 52,
              child: ElevatedButton(
                onPressed: _isParsing ? null : _handleParse,
                child: _isParsing
                    ? const SizedBox(
                        height: 20,
                        width: 20,
                        child: CircularProgressIndicator(
                          strokeWidth: 2,
                          color: AppColors.black,
                        ),
                      )
                    : const Text('Parse SMS'),
              ),
            ),
            const SizedBox(height: AppSpacing.lg),
          ],
        ),
      ),
    );
  }
}
