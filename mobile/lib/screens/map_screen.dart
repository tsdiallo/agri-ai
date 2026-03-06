import 'package:flutter/material.dart';
import 'package:flutter_map/flutter_map.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:latlong2/latlong.dart';
import '../models/weather_model.dart';
import '../services/api_service.dart';
import '../widgets/weather_marker.dart';
import '../theme/app_theme.dart';

final weatherDataProvider =
    FutureProvider.family<WeatherModel, String>((ref, city) async {
  return ApiService().getWeather(city);
});

final selectedMarkerProvider = StateProvider<String?>((ref) => null);

class MapScreen extends ConsumerStatefulWidget {
  const MapScreen({super.key});

  @override
  ConsumerState<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends ConsumerState<MapScreen> {
  final MapController _mapController = MapController();
  WeatherModel? _selectedWeather;

  @override
  Widget build(BuildContext context) {
    return Stack(
      children: [
        // Carte OpenStreetMap
        FlutterMap(
          mapController: _mapController,
          options: const MapOptions(
            initialCenter: LatLng(12.0, -5.0), // Centre Afrique de l'Ouest
            initialZoom: 5.5,
            minZoom: 3,
            maxZoom: 14,
          ),
          children: [
            // Fond de carte sombre
            TileLayer(
              urlTemplate: 'https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png',
              userAgentPackageName: 'com.agriai.app',
              fallbackUrl: 'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
            ),
            // Marqueurs météo
            MarkerLayer(
              markers: ApiService.cities.map((city) {
                final weatherAsync = ref.watch(
                  weatherDataProvider(city['name'] as String),
                );
                return Marker(
                  point: LatLng(city['lat'] as double, city['lon'] as double),
                  width: 80,
                  height: 90,
                  child: weatherAsync.when(
                    data: (weather) => WeatherMarker(
                      weather: weather,
                      onTap: () => setState(() => _selectedWeather = weather),
                    ),
                    loading: () => const _LoadingMarker(),
                    error: (_, __) => const _ErrorMarker(),
                  ),
                );
              }).toList(),
            ),
          ],
        ),

        // Popup météo quand on clique sur un marqueur
        if (_selectedWeather != null)
          Positioned(
            top: 16,
            left: 16,
            right: 16,
            child: WeatherPopup(
              weather: _selectedWeather!,
              onClose: () => setState(() => _selectedWeather = null),
              onChat: () {
                setState(() => _selectedWeather = null);
                // Naviguer vers chat avec le contexte de la ville
                ref.read(_chatCityProvider.notifier).state =
                    _selectedWeather!.city;
              },
            ),
          ),

        // Bouton refresh en bas à droite
        Positioned(
          bottom: 16,
          right: 16,
          child: FloatingActionButton(
            mini: true,
            backgroundColor: AppTheme.darkGray,
            onPressed: () {
              for (final city in ApiService.cities) {
                ref.invalidate(weatherDataProvider(city['name'] as String));
              }
            },
            child: const Icon(Icons.refresh, color: AppTheme.gold),
          ),
        ),

        // Légende en bas à gauche
        const Positioned(
          bottom: 16,
          left: 16,
          child: _MapLegend(),
        ),
      ],
    );
  }
}

// Provider partagé pour pré-remplir le chat avec une ville
final _chatCityProvider = StateProvider<String?>((ref) => null);

class _LoadingMarker extends StatelessWidget {
  const _LoadingMarker();

  @override
  Widget build(BuildContext context) {
    return const SizedBox(
      width: 32,
      height: 32,
      child: CircularProgressIndicator(
        color: AppTheme.gold,
        strokeWidth: 2,
      ),
    );
  }
}

class _ErrorMarker extends StatelessWidget {
  const _ErrorMarker();

  @override
  Widget build(BuildContext context) {
    return const Icon(Icons.error_outline, color: Colors.red, size: 28);
  }
}

class _MapLegend extends StatelessWidget {
  const _MapLegend();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
      decoration: BoxDecoration(
        color: AppTheme.darkGray.withOpacity(0.85),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: AppTheme.gold.withOpacity(0.3)),
      ),
      child: const Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Text('☀️', style: TextStyle(fontSize: 12)),
          SizedBox(width: 4),
          Text('⛅', style: TextStyle(fontSize: 12)),
          SizedBox(width: 4),
          Text('🌧️', style: TextStyle(fontSize: 12)),
          SizedBox(width: 4),
          Text('⛈️', style: TextStyle(fontSize: 12)),
          SizedBox(width: 6),
          Text(
            'Tap pour détails',
            style: TextStyle(color: Colors.grey, fontSize: 10),
          ),
        ],
      ),
    );
  }
}
