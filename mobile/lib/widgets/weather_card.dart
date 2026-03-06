import 'package:flutter/material.dart';
import '../models/weather_model.dart';
import '../theme/app_theme.dart';

class WeatherCard extends StatelessWidget {
  final WeatherModel weather;
  final bool compact;

  const WeatherCard({super.key, required this.weather, this.compact = false});

  @override
  Widget build(BuildContext context) =>
      compact ? _compactCard() : _fullCard();

  Widget _fullCard() {
    return Container(
      decoration: AppTheme.goldBorderCard(radius: 18),
      child: Column(
        children: [
          // Header with gradient
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              gradient: LinearGradient(
                begin: Alignment.topLeft,
                end: Alignment.bottomRight,
                colors: [
                  AppTheme.surface2,
                  AppTheme.surface1,
                ],
              ),
              borderRadius: const BorderRadius.vertical(top: Radius.circular(18)),
            ),
            child: Row(
              children: [
                // Emoji in circle
                Container(
                  width: 52,
                  height: 52,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: AppTheme.surface3,
                    border: Border.all(
                      color: AppTheme.gold.withValues(alpha:0.3),
                      width: 1.5,
                    ),
                  ),
                  child: Center(
                    child: Text(
                      weather.weatherEmoji,
                      style: const TextStyle(fontSize: 24),
                    ),
                  ),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        weather.city,
                        style: const TextStyle(
                          color: AppTheme.gold,
                          fontSize: 18,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      Text(
                        weather.weatherDescription,
                        style: const TextStyle(
                          color: Colors.grey,
                          fontSize: 12,
                        ),
                      ),
                    ],
                  ),
                ),
                // Temperature
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      '${weather.temperature.toStringAsFixed(0)}°',
                      style: const TextStyle(
                        color: AppTheme.white,
                        fontSize: 40,
                        fontWeight: FontWeight.w200,
                        letterSpacing: -2,
                        height: 1,
                      ),
                    ),
                    const Text(
                      'Celsius',
                      style: TextStyle(color: Colors.grey, fontSize: 10),
                    ),
                  ],
                ),
              ],
            ),
          ),
          // Stats row
          Container(
            padding: const EdgeInsets.symmetric(vertical: 14),
            decoration: const BoxDecoration(
              borderRadius: BorderRadius.vertical(bottom: Radius.circular(18)),
            ),
            child: Row(
              mainAxisAlignment: MainAxisAlignment.spaceEvenly,
              children: [
                _Stat(
                  icon: Icons.water_drop_rounded,
                  label: 'Humidité',
                  value: '${weather.humidity.toStringAsFixed(0)}%',
                  color: Colors.blue,
                ),
                _vDivider(),
                _Stat(
                  icon: Icons.grain_rounded,
                  label: 'Pluie',
                  value: '${weather.precipitation.toStringAsFixed(1)}mm',
                  color: Colors.lightBlue,
                ),
                _vDivider(),
                _Stat(
                  icon: Icons.cloud_rounded,
                  label: 'Nuages',
                  value: '${weather.cloudCover.toStringAsFixed(0)}%',
                  color: Colors.blueGrey,
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _compactCard() {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: AppTheme.glassCard(radius: 12),
      child: Row(
        children: [
          Text(weather.weatherEmoji, style: const TextStyle(fontSize: 22)),
          const SizedBox(width: 10),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                weather.city,
                style: const TextStyle(
                  color: AppTheme.gold,
                  fontWeight: FontWeight.w700,
                  fontSize: 13,
                ),
              ),
              Text(
                weather.weatherDescription,
                style: const TextStyle(color: Colors.grey, fontSize: 10),
              ),
            ],
          ),
          const Spacer(),
          Text(
            '${weather.temperature.toStringAsFixed(0)}°C',
            style: const TextStyle(
              color: AppTheme.white,
              fontSize: 18,
              fontWeight: FontWeight.w300,
            ),
          ),
        ],
      ),
    );
  }

  Widget _vDivider() => Container(
        width: 1,
        height: 36,
        color: AppTheme.surface4,
      );
}

class _Stat extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;

  const _Stat({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Icon(icon, color: color, size: 18),
        const SizedBox(height: 5),
        Text(
          value,
          style: const TextStyle(
            color: AppTheme.white,
            fontWeight: FontWeight.w700,
            fontSize: 14,
          ),
        ),
        Text(
          label,
          style: const TextStyle(color: Colors.grey, fontSize: 10),
        ),
      ],
    );
  }
}
