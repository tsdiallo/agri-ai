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

// Provider partagé pour pré-remplir le chat avec une ville
final chatCityProvider = StateProvider<String?>((ref) => null);

class MapScreen extends ConsumerStatefulWidget {
  const MapScreen({super.key});

  @override
  ConsumerState<MapScreen> createState() => _MapScreenState();
}

class _MapScreenState extends ConsumerState<MapScreen>
    with TickerProviderStateMixin {
  final MapController _mapController = MapController();
  WeatherModel? _selectedWeather;
  late AnimationController _sheetCtrl;
  late Animation<Offset> _sheetAnim;

  @override
  void initState() {
    super.initState();
    _sheetCtrl = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 320),
    );
    _sheetAnim = Tween<Offset>(
      begin: const Offset(0, 1),
      end: Offset.zero,
    ).animate(CurvedAnimation(parent: _sheetCtrl, curve: Curves.easeOutCubic));
  }

  @override
  void dispose() {
    _sheetCtrl.dispose();
    super.dispose();
  }

  void _selectCity(WeatherModel weather) {
    setState(() => _selectedWeather = weather);
    _sheetCtrl.forward(from: 0);
    // Centre la carte sur la ville sélectionnée
    _mapController.move(LatLng(weather.lat, weather.lon), 7.0);
  }

  void _closeSheet() {
    _sheetCtrl.reverse().then((_) {
      setState(() => _selectedWeather = null);
    });
    // Revient au centre
    _mapController.move(const LatLng(12.0, -5.0), 5.5);
  }

  @override
  Widget build(BuildContext context) {
    final bottomPad = MediaQuery.of(context).padding.bottom;

    return Stack(
      children: [
        // ── Carte ─────────────────────────────────────────────────────────
        FlutterMap(
          mapController: _mapController,
          options: MapOptions(
            initialCenter: const LatLng(12.0, -5.0),
            initialZoom: 5.5,
            minZoom: 3.0,
            maxZoom: 14.0,
            onTap: (_, __) {
              if (_selectedWeather != null) _closeSheet();
            },
          ),
          children: [
            // Tuiles CartoDB Dark Matter (pas de clé API)
            TileLayer(
              urlTemplate:
                  'https://a.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}.png',
              userAgentPackageName: 'com.agriai.app',
              additionalOptions: const {
                'attribution':
                    '© OpenStreetMap contributors © CARTO',
              },
            ),
            // Marqueurs
            MarkerLayer(
              markers: ApiService.cities.map((city) {
                final cityName = city['name'] as String;
                final weatherAsync = ref.watch(weatherDataProvider(cityName));
                final isSelected = _selectedWeather?.city == cityName;

                return Marker(
                  point: LatLng(city['lat'] as double, city['lon'] as double),
                  width: 72,
                  height: 80,
                  child: weatherAsync.when(
                    data: (weather) => WeatherMarker(
                      weather: weather,
                      isSelected: isSelected,
                      onTap: () => _selectCity(weather),
                    ),
                    loading: () => const _LoadingMarker(),
                    error: (_, __) => const _ErrorMarker(),
                  ),
                );
              }).toList(),
            ),
          ],
        ),

        // ── Overlay: compteur villes + légende ────────────────────────────
        Positioned(
          top: 12,
          left: 12,
          child: _MapInfoChip(
            label: '${ApiService.cities.length} villes surveillées',
            icon: Icons.location_on_rounded,
          ),
        ),

        // ── Contrôles zoom ────────────────────────────────────────────────
        Positioned(
          right: 14,
          bottom: bottomPad + 100,
          child: _ZoomControls(mapController: _mapController),
        ),

        // ── Bouton refresh ────────────────────────────────────────────────
        Positioned(
          right: 14,
          bottom: bottomPad + 170,
          child: _RefreshButton(
            onPressed: () {
              for (final city in ApiService.cities) {
                ref.invalidate(weatherDataProvider(city['name'] as String));
              }
            },
          ),
        ),

        // ── Bottom sheet météo ─────────────────────────────────────────────
        if (_selectedWeather != null)
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            child: SlideTransition(
              position: _sheetAnim,
              child: _WeatherBottomSheet(
                weather: _selectedWeather!,
                onClose: _closeSheet,
                onChat: () {
                  _closeSheet();
                  ref.read(chatCityProvider.notifier).state =
                      _selectedWeather!.city;
                },
                bottomPad: bottomPad,
              ),
            ),
          ),
      ],
    );
  }
}

// ── Info chip ─────────────────────────────────────────────────────────────────
class _MapInfoChip extends StatelessWidget {
  final String label;
  final IconData icon;
  const _MapInfoChip({required this.label, required this.icon});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
      decoration: BoxDecoration(
        color: AppTheme.surface1.withValues(alpha:0.92),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: AppTheme.gold.withValues(alpha:0.3), width: 1),
        boxShadow: AppTheme.softShadow,
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, color: AppTheme.gold, size: 14),
          const SizedBox(width: 6),
          Text(
            label,
            style: const TextStyle(
              color: AppTheme.white,
              fontSize: 11,
              fontWeight: FontWeight.w500,
            ),
          ),
        ],
      ),
    );
  }
}

// ── Zoom controls ──────────────────────────────────────────────────────────────
class _ZoomControls extends StatelessWidget {
  final MapController mapController;
  const _ZoomControls({required this.mapController});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.surface1.withValues(alpha:0.92),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.gold.withValues(alpha:0.25)),
        boxShadow: AppTheme.softShadow,
      ),
      child: Column(
        children: [
          _zoomBtn(Icons.add_rounded, () {
            final zoom = mapController.camera.zoom;
            mapController.move(mapController.camera.center, zoom + 1);
          }),
          Container(height: 1, color: AppTheme.surface4),
          _zoomBtn(Icons.remove_rounded, () {
            final zoom = mapController.camera.zoom;
            mapController.move(mapController.camera.center, zoom - 1);
          }),
        ],
      ),
    );
  }

  Widget _zoomBtn(IconData icon, VoidCallback onTap) => InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(14),
        child: Padding(
          padding: const EdgeInsets.all(10),
          child: Icon(icon, color: AppTheme.gold, size: 22),
        ),
      );
}

// ── Refresh button ────────────────────────────────────────────────────────────
class _RefreshButton extends StatelessWidget {
  final VoidCallback onPressed;
  const _RefreshButton({required this.onPressed});

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.surface1.withValues(alpha:0.92),
        borderRadius: BorderRadius.circular(14),
        border: Border.all(color: AppTheme.gold.withValues(alpha:0.25)),
        boxShadow: AppTheme.softShadow,
      ),
      child: InkWell(
        onTap: onPressed,
        borderRadius: BorderRadius.circular(14),
        child: const Padding(
          padding: EdgeInsets.all(10),
          child: Icon(Icons.refresh_rounded, color: AppTheme.gold, size: 22),
        ),
      ),
    );
  }
}

// ── Bottom sheet météo ────────────────────────────────────────────────────────
class _WeatherBottomSheet extends StatelessWidget {
  final WeatherModel weather;
  final VoidCallback onClose;
  final VoidCallback? onChat;
  final double bottomPad;

  const _WeatherBottomSheet({
    required this.weather,
    required this.onClose,
    this.onChat,
    required this.bottomPad,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: BoxDecoration(
        color: AppTheme.surface1,
        borderRadius: const BorderRadius.vertical(top: Radius.circular(28)),
        border: Border.all(color: AppTheme.gold.withValues(alpha:0.2), width: 1),
        boxShadow: [
          BoxShadow(
            color: AppTheme.gold.withValues(alpha:0.12),
            blurRadius: 30,
            spreadRadius: 2,
          ),
          BoxShadow(
            color: Colors.black.withValues(alpha:0.7),
            blurRadius: 20,
          ),
        ],
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          // Handle
          const SizedBox(height: 12),
          Container(
            width: 40,
            height: 4,
            decoration: BoxDecoration(
              color: AppTheme.surface4,
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(height: 16),

          Padding(
            padding: EdgeInsets.fromLTRB(20, 0, 20, bottomPad + 80),
            child: Column(
              children: [
                // ── Header ─────────────────────────────────────────────
                Row(
                  children: [
                    // Emoji météo dans un cercle
                    Container(
                      width: 56,
                      height: 56,
                      decoration: BoxDecoration(
                        gradient: AppTheme.cardGradient,
                        shape: BoxShape.circle,
                        border: Border.all(
                          color: AppTheme.gold.withValues(alpha:0.35),
                          width: 1.5,
                        ),
                      ),
                      child: Center(
                        child: Text(
                          weather.weatherEmoji,
                          style: const TextStyle(fontSize: 26),
                        ),
                      ),
                    ),
                    const SizedBox(width: 16),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            weather.city,
                            style: const TextStyle(
                              color: AppTheme.gold,
                              fontSize: 20,
                              fontWeight: FontWeight.w700,
                            ),
                          ),
                          Text(
                            weather.weatherDescription,
                            style: const TextStyle(
                              color: Colors.grey,
                              fontSize: 13,
                            ),
                          ),
                        ],
                      ),
                    ),
                    // Temp grande
                    Text(
                      '${weather.temperature.toStringAsFixed(0)}°',
                      style: const TextStyle(
                        color: AppTheme.white,
                        fontSize: 36,
                        fontWeight: FontWeight.w200,
                        letterSpacing: -1,
                      ),
                    ),
                    const SizedBox(width: 4),
                    IconButton(
                      icon: const Icon(Icons.close_rounded, color: Colors.grey, size: 20),
                      onPressed: onClose,
                    ),
                  ],
                ),

                const SizedBox(height: 20),

                // ── Stats row ─────────────────────────────────────────
                Container(
                  padding: const EdgeInsets.symmetric(vertical: 16),
                  decoration: BoxDecoration(
                    color: AppTheme.surface2,
                    borderRadius: BorderRadius.circular(16),
                    border: Border.all(color: AppTheme.gold.withValues(alpha:0.1)),
                  ),
                  child: Row(
                    mainAxisAlignment: MainAxisAlignment.spaceEvenly,
                    children: [
                      _StatItem(
                        icon: Icons.water_drop_rounded,
                        label: 'Humidité',
                        value: '${weather.humidity.toStringAsFixed(0)}%',
                        color: Colors.blue,
                      ),
                      _vDivider(),
                      _StatItem(
                        icon: Icons.grain_rounded,
                        label: 'Pluie',
                        value: '${weather.precipitation.toStringAsFixed(1)}mm',
                        color: Colors.lightBlue,
                      ),
                      _vDivider(),
                      _StatItem(
                        icon: Icons.cloud_rounded,
                        label: 'Nuages',
                        value: '${weather.cloudCover.toStringAsFixed(0)}%',
                        color: Colors.grey,
                      ),
                    ],
                  ),
                ),

                const SizedBox(height: 16),

                // ── Action button ──────────────────────────────────────
                if (onChat != null)
                  SizedBox(
                    width: double.infinity,
                    child: ElevatedButton.icon(
                      onPressed: onChat,
                      icon: const Icon(Icons.smart_toy_rounded, size: 18),
                      label: const Text('Demander conseil à AgriBot'),
                      style: ElevatedButton.styleFrom(
                        padding: const EdgeInsets.symmetric(vertical: 16),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(14),
                        ),
                      ),
                    ),
                  ),
              ],
            ),
          ),
        ],
      ),
    );
  }

  Widget _vDivider() => Container(
        width: 1,
        height: 40,
        color: AppTheme.surface4,
      );
}

class _StatItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;

  const _StatItem({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Icon(icon, color: color, size: 20),
        const SizedBox(height: 6),
        Text(
          value,
          style: const TextStyle(
            color: AppTheme.white,
            fontWeight: FontWeight.w700,
            fontSize: 15,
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

// ── Loading / Error markers ───────────────────────────────────────────────────
class _LoadingMarker extends StatelessWidget {
  const _LoadingMarker();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 44,
      height: 44,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: AppTheme.surface2,
        border: Border.all(color: AppTheme.gold.withValues(alpha:0.4)),
      ),
      child: const Padding(
        padding: EdgeInsets.all(10),
        child: CircularProgressIndicator(
          color: AppTheme.gold,
          strokeWidth: 2,
        ),
      ),
    );
  }
}

class _ErrorMarker extends StatelessWidget {
  const _ErrorMarker();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 44,
      height: 44,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: Colors.red.withValues(alpha:0.15),
        border: Border.all(color: Colors.red.withValues(alpha:0.5)),
      ),
      child: const Icon(Icons.wifi_off_rounded, color: Colors.red, size: 20),
    );
  }
}
