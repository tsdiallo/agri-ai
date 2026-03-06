import 'package:flutter/material.dart';
import '../models/weather_model.dart';
import '../theme/app_theme.dart';

/// Marqueur circulaire premium avec anneau gold animé
class WeatherMarker extends StatefulWidget {
  final WeatherModel weather;
  final bool isSelected;
  final VoidCallback? onTap;

  const WeatherMarker({
    super.key,
    required this.weather,
    this.isSelected = false,
    this.onTap,
  });

  @override
  State<WeatherMarker> createState() => _WeatherMarkerState();
}

class _WeatherMarkerState extends State<WeatherMarker>
    with SingleTickerProviderStateMixin {
  late AnimationController _ctrl;
  late Animation<double> _pulseAnim;
  late Animation<double> _ringAnim;

  @override
  void initState() {
    super.initState();
    _ctrl = AnimationController(
      vsync: this,
      duration: _pulseDuration(widget.weather.weatherType),
    )..repeat(reverse: true);

    _pulseAnim = Tween<double>(begin: 0.92, end: 1.08).animate(
      CurvedAnimation(parent: _ctrl, curve: Curves.easeInOut),
    );
    _ringAnim = Tween<double>(begin: 0.3, end: 0.85).animate(
      CurvedAnimation(parent: _ctrl, curve: Curves.easeInOut),
    );
  }

  Duration _pulseDuration(WeatherType type) => switch (type) {
        WeatherType.stormy => const Duration(milliseconds: 380),
        WeatherType.rainy  => const Duration(milliseconds: 750),
        WeatherType.cloudy => const Duration(milliseconds: 1400),
        WeatherType.sunny  => const Duration(milliseconds: 2000),
      };

  Color _glowColor(WeatherType type) => switch (type) {
        WeatherType.sunny  => const Color(0xFFFF9800),
        WeatherType.cloudy => Colors.blueGrey,
        WeatherType.rainy  => Colors.lightBlue,
        WeatherType.stormy => Colors.deepPurple,
      };

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final glow = _glowColor(widget.weather.weatherType);
    final selected = widget.isSelected;

    return GestureDetector(
      onTap: widget.onTap,
      child: AnimatedBuilder(
        animation: _ctrl,
        builder: (_, __) {
          return Transform.scale(
            scale: _pulseAnim.value,
            child: SizedBox(
              width: 72,
              height: 80,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  // ── Cercle principal ───────────────────────────
                  Stack(
                    alignment: Alignment.center,
                    children: [
                      // Anneau animé externe
                      Container(
                        width: 58,
                        height: 58,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          border: Border.all(
                            color: selected
                                ? AppTheme.gold
                                : glow.withValues(alpha:_ringAnim.value),
                            width: selected ? 2.5 : 1.5,
                          ),
                        ),
                      ),
                      // Corps du marqueur
                      Container(
                        width: 50,
                        height: 50,
                        decoration: BoxDecoration(
                          shape: BoxShape.circle,
                          gradient: selected
                              ? AppTheme.goldGradient
                              : const RadialGradient(
                                  colors: [Color(0xFF222222), Color(0xFF0F0F0F)],
                                ),
                          boxShadow: [
                            BoxShadow(
                              color: selected
                                  ? AppTheme.gold.withValues(alpha:0.5)
                                  : glow.withValues(alpha:0.3),
                              blurRadius: 12,
                              spreadRadius: 1,
                            ),
                          ],
                        ),
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            Text(
                              widget.weather.weatherEmoji,
                              style: const TextStyle(fontSize: 18),
                            ),
                            Text(
                              '${widget.weather.temperature.toStringAsFixed(0)}°',
                              style: TextStyle(
                                color: selected ? AppTheme.black : AppTheme.gold,
                                fontSize: 11,
                                fontWeight: FontWeight.w800,
                                height: 1,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),

                  // ── Nom de la ville ────────────────────────────
                  const SizedBox(height: 4),
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 2),
                    decoration: BoxDecoration(
                      color: selected
                          ? AppTheme.gold
                          : AppTheme.surface1.withValues(alpha:0.9),
                      borderRadius: BorderRadius.circular(6),
                      border: Border.all(
                        color: AppTheme.gold.withValues(alpha:selected ? 0 : 0.4),
                        width: 0.8,
                      ),
                    ),
                    child: Text(
                      // Raccourcir le nom si trop long
                      widget.weather.city.length > 8
                          ? widget.weather.city.substring(0, 7)
                          : widget.weather.city,
                      style: TextStyle(
                        color: selected ? AppTheme.black : AppTheme.white,
                        fontSize: 8,
                        fontWeight: FontWeight.w600,
                      ),
                      overflow: TextOverflow.ellipsis,
                    ),
                  ),
                ],
              ),
            ),
          );
        },
      ),
    );
  }
}
