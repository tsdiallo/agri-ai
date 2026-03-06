import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../services/api_service.dart';
import '../widgets/weather_card.dart';
import '../models/weather_model.dart';
import '../theme/app_theme.dart';

final selectedCityProvider = StateProvider<String>((ref) => 'Dakar');

final recommendProvider =
    FutureProvider.family<Map<String, dynamic>, String>((ref, city) async {
  return ApiService().getRecommendations(city);
});

class RecommendScreen extends ConsumerWidget {
  const RecommendScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final selectedCity = ref.watch(selectedCityProvider);
    final recommendAsync = ref.watch(recommendProvider(selectedCity));

    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Sélecteur de ville
          _CitySelector(
            selectedCity: selectedCity,
            onChanged: (city) =>
                ref.read(selectedCityProvider.notifier).state = city,
          ),
          const SizedBox(height: 16),

          // Contenu
          recommendAsync.when(
            data: (data) => _RecommendContent(data: data),
            loading: () => const _LoadingState(),
            error: (e, _) => _ErrorState(
              message: e.toString(),
              onRetry: () => ref.invalidate(recommendProvider(selectedCity)),
            ),
          ),
        ],
      ),
    );
  }
}

class _CitySelector extends StatelessWidget {
  final String selectedCity;
  final ValueChanged<String> onChanged;

  const _CitySelector({required this.selectedCity, required this.onChanged});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16),
      decoration: BoxDecoration(
        color: AppTheme.darkGray,
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: AppTheme.gold.withOpacity(0.4)),
      ),
      child: DropdownButtonHideUnderline(
        child: DropdownButton<String>(
          value: selectedCity,
          isExpanded: true,
          dropdownColor: AppTheme.darkGray,
          style: const TextStyle(color: AppTheme.gold, fontSize: 16),
          icon: const Icon(Icons.keyboard_arrow_down, color: AppTheme.gold),
          items: ApiService.cities.map((city) {
            return DropdownMenuItem<String>(
              value: city['name'] as String,
              child: Row(
                children: [
                  const Text('📍 ', style: TextStyle(fontSize: 16)),
                  Text(
                    '${city['name']} — ${city['country']}',
                    style: const TextStyle(color: AppTheme.white),
                  ),
                ],
              ),
            );
          }).toList(),
          onChanged: (v) => v != null ? onChanged(v) : null,
        ),
      ),
    );
  }
}

class _RecommendContent extends StatelessWidget {
  final Map<String, dynamic> data;

  const _RecommendContent({required this.data});

  @override
  Widget build(BuildContext context) {
    final weather = data['weather'] as Map<String, dynamic>?;
    final recommendations =
        (data['recommendations'] as List?)?.cast<Map<String, dynamic>>() ?? [];
    final advice = (data['advice'] as List?)?.cast<String>() ?? [];

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        // Carte météo
        if (weather != null) ...[
          WeatherCard(
            weather: WeatherModel.fromJson({
              ...weather,
              'city': data['city'] ?? '',
              'lat': 0.0,
              'lon': 0.0,
            }),
          ),
          const SizedBox(height: 16),
        ],

        // Alertes
        if (advice.isNotEmpty) ...[
          const _SectionTitle(icon: '⚠️', title: 'Alertes'),
          const SizedBox(height: 8),
          ...advice.map((a) => _AlertCard(message: a)),
          const SizedBox(height: 16),
        ],

        // Recommandations cultures
        const _SectionTitle(icon: '🌱', title: 'Cultures Recommandées'),
        const SizedBox(height: 8),
        if (recommendations.isEmpty)
          const _EmptyRecommendations()
        else
          ...recommendations.map((r) => _CropCard(data: r)),

        const SizedBox(height: 24),

        // Calendrier indicatif
        const _SectionTitle(icon: '📅', title: 'Calendrier Agricole'),
        const SizedBox(height: 8),
        const _CropCalendar(),
      ],
    );
  }
}

class _SectionTitle extends StatelessWidget {
  final String icon;
  final String title;

  const _SectionTitle({required this.icon, required this.title});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Text(icon, style: const TextStyle(fontSize: 18)),
        const SizedBox(width: 8),
        Text(
          title,
          style: const TextStyle(
            color: AppTheme.gold,
            fontSize: 16,
            fontWeight: FontWeight.bold,
          ),
        ),
      ],
    );
  }
}

class _AlertCard extends StatelessWidget {
  final String message;
  const _AlertCard({required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
      decoration: BoxDecoration(
        color: Colors.orange.shade900.withOpacity(0.3),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: Colors.orange.shade700.withOpacity(0.4)),
      ),
      child: Row(
        children: [
          const Icon(Icons.warning_amber_rounded, color: Colors.orange, size: 18),
          const SizedBox(width: 10),
          Expanded(
            child: Text(message, style: const TextStyle(color: AppTheme.white)),
          ),
        ],
      ),
    );
  }
}

class _CropCard extends StatelessWidget {
  final Map<String, dynamic> data;
  const _CropCard({required this.data});

  static const _cropEmojis = {
    'Mil': '🌾',
    'Sorgho': '🌿',
    'Riz': '🍚',
    'Arachide': '🥜',
    'Maïs': '🌽',
    'Manioc': '🍠',
  };

  @override
  Widget build(BuildContext context) {
    final culture = data['culture'] as String? ?? '';
    final emoji = _cropEmojis[culture] ?? '🌱';

    return Card(
      margin: const EdgeInsets.only(bottom: 10),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(emoji, style: const TextStyle(fontSize: 28)),
            const SizedBox(width: 12),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    culture,
                    style: const TextStyle(
                      color: AppTheme.gold,
                      fontWeight: FontWeight.bold,
                      fontSize: 15,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    data['reason'] as String? ?? '',
                    style: const TextStyle(color: Colors.grey, fontSize: 13),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    data['advice'] as String? ?? '',
                    style: const TextStyle(color: AppTheme.white, fontSize: 13),
                  ),
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _EmptyRecommendations extends StatelessWidget {
  const _EmptyRecommendations();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppTheme.darkGray,
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Center(
        child: Text(
          'Aucune recommandation disponible pour les conditions actuelles',
          textAlign: TextAlign.center,
          style: TextStyle(color: Colors.grey),
        ),
      ),
    );
  }
}

class _CropCalendar extends StatelessWidget {
  const _CropCalendar();

  static const _calendar = [
    {'crop': 'Mil', 'sow': 'Juin-Juil', 'harvest': 'Oct-Nov', 'emoji': '🌾'},
    {'crop': 'Arachide', 'sow': 'Juin-Août', 'harvest': 'Oct-Nov', 'emoji': '🥜'},
    {'crop': 'Sorgho', 'sow': 'Juil-Août', 'harvest': 'Nov-Déc', 'emoji': '🌿'},
    {'crop': 'Riz', 'sow': 'Juil-Août', 'harvest': 'Nov-Déc', 'emoji': '🍚'},
    {'crop': 'Maïs', 'sow': 'Juin-Juil', 'harvest': 'Sep-Oct', 'emoji': '🌽'},
  ];

  @override
  Widget build(BuildContext context) {
    return Card(
      child: Column(
        children: [
          _calHeader(),
          ..._calendar.map((c) => _calRow(c)),
        ],
      ),
    );
  }

  Widget _calHeader() => Container(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        decoration: const BoxDecoration(
          color: AppTheme.mediumGray,
          borderRadius: BorderRadius.only(
            topLeft: Radius.circular(12),
            topRight: Radius.circular(12),
          ),
        ),
        child: const Row(
          children: [
            Expanded(child: Text('Culture', style: TextStyle(color: AppTheme.gold, fontWeight: FontWeight.bold))),
            Expanded(child: Text('Semis', style: TextStyle(color: AppTheme.gold, fontWeight: FontWeight.bold))),
            Expanded(child: Text('Récolte', style: TextStyle(color: AppTheme.gold, fontWeight: FontWeight.bold))),
          ],
        ),
      );

  Widget _calRow(Map<String, String> c) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        child: Row(
          children: [
            Expanded(
              child: Row(
                children: [
                  Text(c['emoji']!, style: const TextStyle(fontSize: 16)),
                  const SizedBox(width: 6),
                  Text(c['crop']!, style: const TextStyle(color: AppTheme.white)),
                ],
              ),
            ),
            Expanded(child: Text(c['sow']!, style: const TextStyle(color: Colors.grey, fontSize: 12))),
            Expanded(child: Text(c['harvest']!, style: const TextStyle(color: Colors.grey, fontSize: 12))),
          ],
        ),
      );
}

class _LoadingState extends StatelessWidget {
  const _LoadingState();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Padding(
        padding: EdgeInsets.all(40),
        child: CircularProgressIndicator(color: AppTheme.gold),
      ),
    );
  }
}

class _ErrorState extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;

  const _ErrorState({required this.message, required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            const Icon(Icons.wifi_off, color: Colors.red, size: 48),
            const SizedBox(height: 12),
            const Text(
              'Serveur non disponible',
              style: TextStyle(color: AppTheme.white, fontWeight: FontWeight.bold),
            ),
            const SizedBox(height: 8),
            Text(
              'Démarrez le backend:\ncd backend && python api.py',
              textAlign: TextAlign.center,
              style: const TextStyle(color: Colors.grey, fontSize: 12),
            ),
            const SizedBox(height: 16),
            ElevatedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh),
              label: const Text('Réessayer'),
            ),
          ],
        ),
      ),
    );
  }
}
