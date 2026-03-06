import 'package:flutter/material.dart';
import '../models/weather_model.dart';
import '../theme/app_theme.dart';

/// Marqueur météo animé pour la carte
class WeatherMarker extends StatefulWidget {
  final WeatherModel weather;
  final VoidCallback? onTap;

  const WeatherMarker({super.key, required this.weather, this.onTap});

  @override
  State<WeatherMarker> createState() => _WeatherMarkerState();
}

class _WeatherMarkerState extends State<WeatherMarker>
    with SingleTickerProviderStateMixin {
  late AnimationController _controller;
  late Animation<double> _scaleAnim;
  late Animation<double> _opacityAnim;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: _animDuration(widget.weather.weatherType),
    )..repeat(reverse: true);

    _scaleAnim = Tween<double>(begin: 0.9, end: 1.1).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeInOut),
    );
    _opacityAnim = Tween<double>(begin: 0.7, end: 1.0).animate(
      CurvedAnimation(parent: _controller, curve: Curves.easeInOut),
    );
  }

  Duration _animDuration(WeatherType type) {
    switch (type) {
      case WeatherType.stormy:
        return const Duration(milliseconds: 400);
      case WeatherType.rainy:
        return const Duration(milliseconds: 800);
      case WeatherType.cloudy:
        return const Duration(milliseconds: 1500);
      case WeatherType.sunny:
        return const Duration(milliseconds: 2000);
    }
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      onTap: widget.onTap,
      child: AnimatedBuilder(
        animation: _controller,
        builder: (_, __) => Transform.scale(
          scale: _scaleAnim.value,
          child: Opacity(
            opacity: _opacityAnim.value,
            child: Container(
              padding: const EdgeInsets.all(6),
              decoration: BoxDecoration(
                color: AppTheme.darkGray.withOpacity(0.9),
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppTheme.gold.withOpacity(0.6), width: 1),
                boxShadow: [
                  BoxShadow(
                    color: _glowColor(widget.weather.weatherType),
                    blurRadius: 8,
                    spreadRadius: 1,
                  ),
                ],
              ),
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(widget.weather.weatherEmoji, style: const TextStyle(fontSize: 20)),
                  const SizedBox(height: 2),
                  Text(
                    '${widget.weather.temperature.toStringAsFixed(0)}°',
                    style: const TextStyle(
                      color: AppTheme.gold,
                      fontSize: 11,
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  Text(
                    widget.weather.city,
                    style: const TextStyle(color: AppTheme.white, fontSize: 9),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Color _glowColor(WeatherType type) {
    switch (type) {
      case WeatherType.sunny:
        return Colors.orange.withOpacity(0.3);
      case WeatherType.cloudy:
        return Colors.grey.withOpacity(0.3);
      case WeatherType.rainy:
        return Colors.blue.withOpacity(0.3);
      case WeatherType.stormy:
        return Colors.purple.withOpacity(0.4);
    }
  }
}

/// Popup d'info météo quand on clique sur un marqueur
class WeatherPopup extends StatelessWidget {
  final WeatherModel weather;
  final VoidCallback onClose;
  final VoidCallback? onChat;

  const WeatherPopup({
    super.key,
    required this.weather,
    required this.onClose,
    this.onChat,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 220,
      padding: const EdgeInsets.all(12),
      decoration: BoxDecoration(
        color: AppTheme.darkGray,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.gold.withOpacity(0.5)),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Text(weather.weatherEmoji, style: const TextStyle(fontSize: 24)),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  weather.city,
                  style: const TextStyle(
                    color: AppTheme.gold,
                    fontWeight: FontWeight.bold,
                    fontSize: 16,
                  ),
                ),
              ),
              IconButton(
                icon: const Icon(Icons.close, size: 16, color: Colors.grey),
                onPressed: onClose,
                padding: EdgeInsets.zero,
                constraints: const BoxConstraints(),
              ),
            ],
          ),
          const SizedBox(height: 8),
          _infoRow('🌡️', '${weather.temperature.toStringAsFixed(1)}°C'),
          _infoRow('💧', '${weather.humidity.toStringAsFixed(0)}%'),
          _infoRow('🌧️', '${weather.precipitation.toStringAsFixed(1)}mm'),
          _infoRow('☁️', '${weather.cloudCover.toStringAsFixed(0)}%'),
          const SizedBox(height: 8),
          Text(
            weather.weatherDescription,
            style: const TextStyle(color: Colors.grey, fontSize: 12),
          ),
          if (onChat != null) ...[
            const SizedBox(height: 8),
            SizedBox(
              width: double.infinity,
              child: ElevatedButton.icon(
                onPressed: onChat,
                icon: const Icon(Icons.chat, size: 14),
                label: const Text('Demander conseil', style: TextStyle(fontSize: 12)),
                style: ElevatedButton.styleFrom(
                  padding: const EdgeInsets.symmetric(vertical: 8),
                ),
              ),
            ),
          ],
        ],
      ),
    );
  }

  Widget _infoRow(String icon, String value) => Padding(
        padding: const EdgeInsets.symmetric(vertical: 2),
        child: Row(
          children: [
            Text(icon, style: const TextStyle(fontSize: 14)),
            const SizedBox(width: 6),
            Text(value, style: const TextStyle(color: AppTheme.white, fontSize: 13)),
          ],
        ),
      );
}
