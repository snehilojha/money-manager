import 'dart:math';

import 'package:flutter/material.dart';

import '../../../core/theme/app_colors.dart';
import '../../../core/theme/app_typography.dart';

/// Single ring showing spent vs budget ratio.
///
/// Animates fill from 0 to current percentage on first build.
class SpendingRing extends StatelessWidget {
  /// Create a spending ring.
  const SpendingRing({
    super.key,
    required this.spent,
    required this.budget,
    this.size = 120,
    this.strokeWidth = 10,
  });

  /// Amount spent in current period.
  final double spent;

  /// Budget limit.
  final double budget;

  /// Widget diameter.
  final double size;

  /// Ring stroke width.
  final double strokeWidth;

  @override
  Widget build(BuildContext context) {
    final percent = budget > 0 ? (spent / budget).clamp(0.0, 1.5) : 0.0;
    final percentInt = (percent * 100).round();
    final color = _colorForPercent(percent);

    return SizedBox(
      width: size,
      height: size,
      child: Stack(
        alignment: Alignment.center,
        children: [
          // Background ring
          CustomPaint(
            size: Size(size, size),
            painter: _RingPainter(
              percent: 1.0,
              color: AppColors.surfaceVariant,
              strokeWidth: strokeWidth,
            ),
          ),
          // Filled ring
          TweenAnimationBuilder<double>(
            tween: Tween(begin: 0, end: percent.clamp(0.0, 1.0)),
            duration: const Duration(milliseconds: 800),
            curve: Curves.easeOutCubic,
            builder: (context, value, child) {
              return CustomPaint(
                size: Size(size, size),
                painter: _RingPainter(
                  percent: value,
                  color: color,
                  strokeWidth: strokeWidth,
                ),
              );
            },
          ),
          // Center text
          Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(
                '$percentInt%',
                style: AppTypography.numberMedium.copyWith(color: color),
              ),
              Text('spent', style: AppTypography.labelSmall),
            ],
          ),
        ],
      ),
    );
  }

  /// Color interpolation: green → amber → red based on percentage.
  Color _colorForPercent(double percent) {
    if (percent <= 0.5) return AppColors.credit;
    if (percent <= 0.8) return AppColors.warning;
    return AppColors.debit;
  }
}

class _RingPainter extends CustomPainter {
  _RingPainter({
    required this.percent,
    required this.color,
    required this.strokeWidth,
  });

  final double percent;
  final Color color;
  final double strokeWidth;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (size.width - strokeWidth) / 2;

    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeWidth
      ..strokeCap = StrokeCap.round;

    const startAngle = -pi / 2;
    final sweepAngle = 2 * pi * percent;

    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      startAngle,
      sweepAngle,
      false,
      paint,
    );
  }

  @override
  bool shouldRepaint(_RingPainter oldDelegate) {
    return oldDelegate.percent != percent || oldDelegate.color != color;
  }
}
