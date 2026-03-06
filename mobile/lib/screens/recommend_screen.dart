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

    return Column(
      children: [
        // ── Sélecteur de villes horizontal ─────────────────────────────
        _CityScrollSelector(
          selectedCity: selectedCity,
          onChanged: (city) =>
              ref.read(selectedCityProvider.notifier).state = city,
        ),

        // ── Contenu ─────────────────────────────────────────────────────
        Expanded(
          child: recommendAsync.when(
            data: (data) => _RecommendContent(data: data),
            loading: () => const _LoadingState(),
            error: (e, _) => _ErrorState(
              onRetry: () =>
                  ref.invalidate(recommendProvider(selectedCity)),
            ),
          ),
        ),
      ],
    );
  }
}

// ── City scroll selector ──────────────────────────────────────────────────────
class _CityScrollSelector extends StatelessWidget {
  final String selectedCity;
  final ValueChanged<String> onChanged;

  const _CityScrollSelector({
    required this.selectedCity,
    required this.onChanged,
  });

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 52,
      decoration: BoxDecoration(
        color: AppTheme.surface0,
        border: Border(bottom: BorderSide(color: AppTheme.surface4)),
      ),
      child: ListView.separated(
        scrollDirection: Axis.horizontal,
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        itemCount: ApiService.cities.length,
        separatorBuilder: (_, __) => const SizedBox(width: 8),
        itemBuilder: (_, i) {
          final city = ApiService.cities[i];
          final name = city['name'] as String;
          final isSelected = name == selectedCity;

          return GestureDetector(
            onTap: () => onChanged(name),
            child: AnimatedContainer(
              duration: const Duration(milliseconds: 200),
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
              decoration: BoxDecoration(
                gradient: isSelected ? AppTheme.goldGradient : null,
                color: isSelected ? null : AppTheme.surface3,
                borderRadius: BorderRadius.circular(20),
                border: Border.all(
                  color: isSelected
                      ? Colors.transparent
                      : AppTheme.gold.withValues(alpha:0.2),
                ),
                boxShadow: isSelected
                    ? [
                        BoxShadow(
                          color: AppTheme.gold.withValues(alpha:0.3),
                          blurRadius: 8,
                        )
                      ]
                    : null,
              ),
              child: Row(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    '📍',
                    style: TextStyle(fontSize: isSelected ? 12 : 10),
                  ),
                  const SizedBox(width: 5),
                  Text(
                    name,
                    style: TextStyle(
                      color: isSelected ? AppTheme.black : AppTheme.white,
                      fontSize: 12,
                      fontWeight: isSelected ? FontWeight.w700 : FontWeight.w400,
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

// ── Recommend content ─────────────────────────────────────────────────────────
class _RecommendContent extends StatelessWidget {
  final Map<String, dynamic> data;

  const _RecommendContent({required this.data});

  @override
  Widget build(BuildContext context) {
    final weather = data['weather'] as Map<String, dynamic>?;
    final recommendations =
        (data['recommendations'] as List?)?.cast<Map<String, dynamic>>() ?? [];
    final advice = (data['advice'] as List?)?.cast<String>() ?? [];

    return SingleChildScrollView(
      padding: EdgeInsets.fromLTRB(
        16, 16, 16, MediaQuery.of(context).padding.bottom + 90,
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // ── Carte météo ───────────────────────────────────────────────
          if (weather != null) ...[
            WeatherCard(
              weather: WeatherModel.fromJson({
                ...weather,
                'city': data['city'] ?? '',
                'lat': 0.0,
                'lon': 0.0,
              }),
            ),
            const SizedBox(height: 20),
          ],

          // ── Alertes ───────────────────────────────────────────────────
          if (advice.isNotEmpty) ...[
            _SectionHeader(icon: Icons.warning_amber_rounded, title: 'Alertes', color: Colors.orange),
            const SizedBox(height: 10),
            ...advice.map((a) => _AlertCard(message: a)),
            const SizedBox(height: 20),
          ],

          // ── Cultures recommandées ─────────────────────────────────────
          _SectionHeader(icon: Icons.eco_rounded, title: 'Cultures Recommandées', color: AppTheme.gold),
          const SizedBox(height: 10),

          if (recommendations.isEmpty)
            _EmptyCard(message: 'Aucune recommandation pour les conditions actuelles.')
          else
            ...recommendations.map((r) => _CropCard(data: r)),

          const SizedBox(height: 20),

          // ── Calendrier agricole ───────────────────────────────────────
          _SectionHeader(icon: Icons.calendar_month_rounded, title: 'Calendrier Agricole', color: AppTheme.gold),
          const SizedBox(height: 10),
          const _CropCalendar(),
        ],
      ),
    );
  }
}

// ── Section header ────────────────────────────────────────────────────────────
class _SectionHeader extends StatelessWidget {
  final IconData icon;
  final String title;
  final Color color;

  const _SectionHeader({
    required this.icon,
    required this.title,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 32,
          height: 32,
          decoration: BoxDecoration(
            color: color.withValues(alpha:0.12),
            borderRadius: BorderRadius.circular(8),
          ),
          child: Icon(icon, color: color, size: 18),
        ),
        const SizedBox(width: 10),
        Text(
          title,
          style: const TextStyle(
            color: AppTheme.white,
            fontSize: 15,
            fontWeight: FontWeight.w700,
          ),
        ),
      ],
    );
  }
}

// ── Alert card ────────────────────────────────────────────────────────────────
class _AlertCard extends StatelessWidget {
  final String message;
  const _AlertCard({required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      margin: const EdgeInsets.only(bottom: 8),
      padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 12),
      decoration: BoxDecoration(
        color: Colors.orange.withValues(alpha:0.08),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.orange.withValues(alpha:0.3)),
      ),
      child: Row(
        children: [
          const Icon(Icons.warning_amber_rounded, color: Colors.orange, size: 18),
          const SizedBox(width: 10),
          Expanded(
            child: Text(
              message,
              style: const TextStyle(color: AppTheme.white, fontSize: 13, height: 1.4),
            ),
          ),
        ],
      ),
    );
  }
}

// ── Crop card ─────────────────────────────────────────────────────────────────
class _CropCard extends StatelessWidget {
  final Map<String, dynamic> data;

  static const _cropEmojis = {
    'Mil': '🌾', 'Sorgho': '🌿', 'Riz': '🍚',
    'Arachide': '🥜', 'Maïs': '🌽', 'Manioc': '🍠',
  };

  const _CropCard({required this.data});

  @override
  Widget build(BuildContext context) {
    final culture = data['culture'] as String? ?? '';
    final emoji   = _cropEmojis[culture] ?? '🌱';

    return Container(
      margin: const EdgeInsets.only(bottom: 10),
      decoration: AppTheme.goldBorderCard(radius: 14),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            // Emoji in circle
            Container(
              width: 48,
              height: 48,
              decoration: BoxDecoration(
                color: AppTheme.surface3,
                shape: BoxShape.circle,
                border: Border.all(color: AppTheme.gold.withValues(alpha:0.3)),
              ),
              child: Center(
                child: Text(emoji, style: const TextStyle(fontSize: 22)),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    culture,
                    style: const TextStyle(
                      color: AppTheme.gold,
                      fontWeight: FontWeight.w700,
                      fontSize: 15,
                    ),
                  ),
                  const SizedBox(height: 4),
                  if ((data['reason'] as String?) != null &&
                      (data['reason'] as String).isNotEmpty)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 4),
                      child: Text(
                        data['reason'] as String,
                        style: const TextStyle(color: Colors.grey, fontSize: 12, height: 1.4),
                      ),
                    ),
                  if ((data['advice'] as String?) != null &&
                      (data['advice'] as String).isNotEmpty)
                    Container(
                      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 6),
                      decoration: BoxDecoration(
                        color: AppTheme.gold.withValues(alpha:0.08),
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: AppTheme.gold.withValues(alpha:0.15)),
                      ),
                      child: Text(
                        data['advice'] as String,
                        style: const TextStyle(
                          color: AppTheme.white,
                          fontSize: 12,
                          height: 1.4,
                        ),
                      ),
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

// ── Empty card ────────────────────────────────────────────────────────────────
class _EmptyCard extends StatelessWidget {
  final String message;
  const _EmptyCard({required this.message});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(20),
      decoration: AppTheme.glassCard(radius: 14),
      child: Center(
        child: Text(
          message,
          textAlign: TextAlign.center,
          style: const TextStyle(color: Colors.grey, fontSize: 13, height: 1.5),
        ),
      ),
    );
  }
}

// ── Calendrier ────────────────────────────────────────────────────────────────
class _CropCalendar extends StatelessWidget {
  const _CropCalendar();

  static const _calendar = [
    {'crop': 'Mil',      'sow': 'Juin–Juil',  'harvest': 'Oct–Nov', 'emoji': '🌾'},
    {'crop': 'Arachide', 'sow': 'Juin–Août',  'harvest': 'Oct–Nov', 'emoji': '🥜'},
    {'crop': 'Sorgho',   'sow': 'Juil–Août',  'harvest': 'Nov–Déc', 'emoji': '🌿'},
    {'crop': 'Riz',      'sow': 'Juil–Août',  'harvest': 'Nov–Déc', 'emoji': '🍚'},
    {'crop': 'Maïs',     'sow': 'Juin–Juil',  'harvest': 'Sep–Oct', 'emoji': '🌽'},
  ];

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: AppTheme.goldBorderCard(radius: 14),
      child: Column(
        children: [
          // Header
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
            decoration: BoxDecoration(
              color: AppTheme.surface2,
              borderRadius: const BorderRadius.vertical(top: Radius.circular(14)),
            ),
            child: const Row(
              children: [
                Expanded(child: _ColHeader('Culture')),
                Expanded(child: _ColHeader('Semis')),
                Expanded(child: _ColHeader('Récolte')),
              ],
            ),
          ),
          // Rows
          ...List.generate(_calendar.length, (i) {
            final c = _calendar[i];
            return Container(
              decoration: BoxDecoration(
                color: i.isEven ? AppTheme.surface1 : AppTheme.surface0,
                borderRadius: i == _calendar.length - 1
                    ? const BorderRadius.vertical(bottom: Radius.circular(14))
                    : null,
              ),
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
              child: Row(
                children: [
                  Expanded(
                    child: Row(
                      children: [
                        Text(c['emoji']!, style: const TextStyle(fontSize: 15)),
                        const SizedBox(width: 8),
                        Text(
                          c['crop']!,
                          style: const TextStyle(
                            color: AppTheme.white,
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ],
                    ),
                  ),
                  Expanded(
                    child: _badge(c['sow']!, const Color(0xFF1A3A2A), Colors.green),
                  ),
                  Expanded(
                    child: _badge(c['harvest']!, const Color(0xFF3A2A10), Colors.orange),
                  ),
                ],
              ),
            );
          }),
        ],
      ),
    );
  }

  Widget _badge(String text, Color bg, Color fg) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
        decoration: BoxDecoration(
          color: bg,
          borderRadius: BorderRadius.circular(8),
          border: Border.all(color: fg.withValues(alpha:0.3)),
        ),
        child: Text(
          text,
          style: TextStyle(color: fg, fontSize: 11, fontWeight: FontWeight.w600),
        ),
      );
}

class _ColHeader extends StatelessWidget {
  final String text;
  const _ColHeader(this.text);

  @override
  Widget build(BuildContext context) => Text(
        text,
        style: const TextStyle(
          color: AppTheme.gold,
          fontSize: 12,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.3,
        ),
      );
}

// ── Loading & Error ───────────────────────────────────────────────────────────
class _LoadingState extends StatelessWidget {
  const _LoadingState();

  @override
  Widget build(BuildContext context) {
    return const Center(
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          CircularProgressIndicator(color: AppTheme.gold, strokeWidth: 2),
          SizedBox(height: 12),
          Text('Chargement…', style: TextStyle(color: Colors.grey, fontSize: 13)),
        ],
      ),
    );
  }
}

class _ErrorState extends StatelessWidget {
  final VoidCallback onRetry;
  const _ErrorState({required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 64,
              height: 64,
              decoration: BoxDecoration(
                color: Colors.red.withValues(alpha:0.1),
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.wifi_off_rounded, color: Colors.red, size: 30),
            ),
            const SizedBox(height: 16),
            const Text(
              'Serveur non disponible',
              style: TextStyle(
                color: AppTheme.white,
                fontWeight: FontWeight.w700,
                fontSize: 16,
              ),
            ),
            const SizedBox(height: 8),
            const Text(
              'cd backend && python api.py',
              textAlign: TextAlign.center,
              style: TextStyle(
                color: Colors.grey,
                fontSize: 12,
                fontFamily: 'monospace',
              ),
            ),
            const SizedBox(height: 20),
            ElevatedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded, size: 16),
              label: const Text('Réessayer'),
            ),
          ],
        ),
      ),
    );
  }
}
