import 'package:flutter/material.dart';
import '../models/weather_model.dart';
import '../theme/app_theme.dart';

class WeatherCard extends StatelessWidget {
  final WeatherModel weather;
  final bool compact;

  const WeatherCard({super.key, required this.weather, this.compact = false});

  @override
  Widget build(BuildContext context) {
    if (compact) return _compactCard();
    return _fullCard();
  }

  Widget _fullCard() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Text(weather.weatherEmoji, style: const TextStyle(fontSize: 32)),
                const SizedBox(width: 12),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      weather.city,
                      style: const TextStyle(
                        color: AppTheme.gold,
                        fontSize: 18,
                        fontWeight: FontWeight.bold,
                      ),
                    ),
                    Text(
                      weather.weatherDescription,
                      style: const TextStyle(color: Colors.grey, fontSize: 13),
                    ),
                  ],
                ),
                const Spacer(),
                Text(
                  '${weather.temperature.toStringAsFixed(1)}°C',
                  style: const TextStyle(
                    color: AppTheme.white,
                    fontSize: 28,
                    fontWeight: FontWeight.w300,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),
            const Divider(color: AppTheme.lightGray),
            const SizedBox(height: 8),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceAround,
              children: [
                _stat('💧', 'Humidité', '${weather.humidity.toStringAsFixed(0)}%'),
                _stat('🌧️', 'Pluie', '${weather.precipitation.toStringAsFixed(1)}mm'),
                _stat('☁️', 'Nuages', '${weather.cloudCover.toStringAsFixed(0)}%'),
              ],
            ),
          ],
        ),
      ),
    );
  }

  Widget _compactCard() {
    return Card(
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        child: Row(
          children: [
            Text(weather.weatherEmoji, style: const TextStyle(fontSize: 20)),
            const SizedBox(width: 8),
            Text(
              weather.city,
              style: const TextStyle(color: AppTheme.gold, fontWeight: FontWeight.bold),
            ),
            const Spacer(),
            Text(
              '${weather.temperature.toStringAsFixed(0)}°C',
              style: const TextStyle(color: AppTheme.white, fontSize: 16),
            ),
          ],
        ),
      ),
    );
  }

  Widget _stat(String emoji, String label, String value) {
    return Column(
      children: [
        Text(emoji, style: const TextStyle(fontSize: 18)),
        const SizedBox(height: 4),
        Text(value, style: const TextStyle(color: AppTheme.white, fontWeight: FontWeight.bold)),
        Text(label, style: const TextStyle(color: Colors.grey, fontSize: 11)),
      ],
    );
  }
}
