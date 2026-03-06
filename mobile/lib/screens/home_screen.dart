import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'map_screen.dart';
import 'chat_screen.dart';
import 'recommend_screen.dart';
import '../theme/app_theme.dart';

final selectedLanguageProvider = StateProvider<String>((ref) => 'fr');
final selectedTabProvider      = StateProvider<int>((ref) => 0);

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  static const _screens = [MapScreen(), ChatScreen(), RecommendScreen()];

  static const _tabs = [
    _NavItem(icon: Icons.map_outlined,     activeIcon: Icons.map_rounded,         label: 'Carte'),
    _NavItem(icon: Icons.chat_bubble_outline, activeIcon: Icons.chat_bubble_rounded, label: 'AgriBot'),
    _NavItem(icon: Icons.eco_outlined,     activeIcon: Icons.eco_rounded,         label: 'Cultures'),
  ];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final selectedTab = ref.watch(selectedTabProvider);
    final language    = ref.watch(selectedLanguageProvider);

    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: const SystemUiOverlayStyle(
        statusBarColor: Colors.transparent,
        statusBarBrightness: Brightness.dark,
        statusBarIconBrightness: Brightness.light,
      ),
      child: Scaffold(
        backgroundColor: AppTheme.surface0,
        extendBody: true,
        body: Column(
          children: [
            // ── Header premium ───────────────────────────────────────────
            _PremiumHeader(language: language, selectedTab: selectedTab),
            // ── Screens ──────────────────────────────────────────────────
            Expanded(
              child: IndexedStack(
                index: selectedTab,
                children: _screens,
              ),
            ),
          ],
        ),
        // ── Floating pill navigation ──────────────────────────────────────
        bottomNavigationBar: _FloatingNavBar(
          selectedIndex: selectedTab,
          items: _tabs,
          onTap: (i) => ref.read(selectedTabProvider.notifier).state = i,
        ),
      ),
    );
  }
}

// ── Premium header ────────────────────────────────────────────────────────────
class _PremiumHeader extends ConsumerWidget {
  final String language;
  final int selectedTab;

  const _PremiumHeader({required this.language, required this.selectedTab});

  static const _titles = ['Carte Météo', 'AgriBot', 'Cultures'];

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final top = MediaQuery.of(context).padding.top;

    return Container(
      color: AppTheme.surface0,
      padding: EdgeInsets.fromLTRB(20, top + 12, 12, 14),
      child: Row(
        children: [
          // Logo + title
          Container(
            width: 36,
            height: 36,
            decoration: BoxDecoration(
              gradient: AppTheme.goldGradient,
              borderRadius: BorderRadius.circular(10),
              boxShadow: [
                BoxShadow(
                  color: AppTheme.gold.withValues(alpha:0.4),
                  blurRadius: 10,
                  offset: const Offset(0, 2),
                ),
              ],
            ),
            child: const Center(
              child: Text('🌾', style: TextStyle(fontSize: 18)),
            ),
          ),
          const SizedBox(width: 12),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ShaderMask(
                shaderCallback: (bounds) =>
                    AppTheme.goldHorizontal.createShader(bounds),
                child: const Text(
                  'AgriAI',
                  style: TextStyle(
                    color: Colors.white,
                    fontSize: 18,
                    fontWeight: FontWeight.w800,
                    letterSpacing: 1.0,
                  ),
                ),
              ),
              Text(
                _titles[selectedTab],
                style: const TextStyle(
                  color: Colors.grey,
                  fontSize: 11,
                  letterSpacing: 0.5,
                ),
              ),
            ],
          ),
          const Spacer(),
          // Language selector
          _LanguageButton(language: language),
        ],
      ),
    );
  }
}

class _LanguageButton extends ConsumerWidget {
  final String language;
  const _LanguageButton({required this.language});

  String get _flag => switch (language) {
        'wo' => '🇸🇳',
        'en' => '🇬🇧',
        _    => '🇫🇷',
      };

  String get _label => switch (language) {
        'wo' => 'WO',
        'en' => 'EN',
        _    => 'FR',
      };

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    return PopupMenuButton<String>(
      tooltip: 'Langue',
      color: AppTheme.surface2,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: BorderSide(color: AppTheme.gold.withValues(alpha:0.25)),
      ),
      onSelected: (lang) =>
          ref.read(selectedLanguageProvider.notifier).state = lang,
      itemBuilder: (_) => [
        _langItem('fr', '🇫🇷', 'Français'),
        _langItem('wo', '🇸🇳', 'Wolof'),
        _langItem('en', '🇬🇧', 'English'),
      ],
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
        decoration: BoxDecoration(
          color: AppTheme.surface3,
          borderRadius: BorderRadius.circular(20),
          border: Border.all(color: AppTheme.gold.withValues(alpha:0.3)),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(_flag, style: const TextStyle(fontSize: 16)),
            const SizedBox(width: 5),
            Text(
              _label,
              style: const TextStyle(
                color: AppTheme.gold,
                fontSize: 11,
                fontWeight: FontWeight.w700,
                letterSpacing: 0.5,
              ),
            ),
            const SizedBox(width: 2),
            const Icon(Icons.keyboard_arrow_down, color: AppTheme.gold, size: 14),
          ],
        ),
      ),
    );
  }

  PopupMenuItem<String> _langItem(String value, String flag, String label) =>
      PopupMenuItem(
        value: value,
        child: Row(
          children: [
            Text(flag, style: const TextStyle(fontSize: 18)),
            const SizedBox(width: 10),
            Text(label, style: const TextStyle(color: AppTheme.white, fontSize: 14)),
          ],
        ),
      );
}

// ── Floating pill navigation ───────────────────────────────────────────────────
class _FloatingNavBar extends StatelessWidget {
  final int selectedIndex;
  final List<_NavItem> items;
  final ValueChanged<int> onTap;

  const _FloatingNavBar({
    required this.selectedIndex,
    required this.items,
    required this.onTap,
  });

  @override
  Widget build(BuildContext context) {
    final bottom = MediaQuery.of(context).padding.bottom;

    return Container(
      color: Colors.transparent,
      padding: EdgeInsets.fromLTRB(24, 0, 24, bottom + 16),
      child: Container(
        height: 64,
        decoration: BoxDecoration(
          color: AppTheme.surface1,
          borderRadius: BorderRadius.circular(32),
          border: Border.all(color: AppTheme.gold.withValues(alpha:0.22), width: 1),
          boxShadow: [
            BoxShadow(
              color: AppTheme.gold.withValues(alpha:0.12),
              blurRadius: 24,
              spreadRadius: 1,
            ),
            BoxShadow(
              color: Colors.black.withValues(alpha:0.6),
              blurRadius: 12,
              offset: const Offset(0, 4),
            ),
          ],
        ),
        child: Row(
          children: List.generate(items.length, (i) {
            final selected = i == selectedIndex;
            return Expanded(
              child: GestureDetector(
                onTap: () => onTap(i),
                behavior: HitTestBehavior.opaque,
                child: AnimatedContainer(
                  duration: const Duration(milliseconds: 250),
                  curve: Curves.easeInOut,
                  margin: const EdgeInsets.all(6),
                  decoration: BoxDecoration(
                    gradient: selected ? AppTheme.goldGradient : null,
                    borderRadius: BorderRadius.circular(26),
                    boxShadow: selected
                        ? [
                            BoxShadow(
                              color: AppTheme.gold.withValues(alpha:0.35),
                              blurRadius: 12,
                              spreadRadius: 1,
                            )
                          ]
                        : null,
                  ),
                  child: Column(
                    mainAxisAlignment: MainAxisAlignment.center,
                    children: [
                      Icon(
                        selected ? items[i].activeIcon : items[i].icon,
                        color: selected ? AppTheme.black : Colors.grey,
                        size: 20,
                      ),
                      const SizedBox(height: 2),
                      Text(
                        items[i].label,
                        style: TextStyle(
                          color: selected ? AppTheme.black : Colors.grey,
                          fontSize: 10,
                          fontWeight: selected ? FontWeight.w700 : FontWeight.w400,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            );
          }),
        ),
      ),
    );
  }
}

class _NavItem {
  final IconData icon;
  final IconData activeIcon;
  final String label;

  const _NavItem({
    required this.icon,
    required this.activeIcon,
    required this.label,
  });
}
