import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'map_screen.dart';
import 'chat_screen.dart';
import 'recommend_screen.dart';
import '../theme/app_theme.dart';

final selectedLanguageProvider = StateProvider<String>((ref) => 'fr');
final selectedTabProvider = StateProvider<int>((ref) => 0);

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final selectedTab = ref.watch(selectedTabProvider);
    final language = ref.watch(selectedLanguageProvider);

    const screens = [MapScreen(), ChatScreen(), RecommendScreen()];

    return Scaffold(
      appBar: AppBar(
        title: const Text('🌾 AgriAI'),
        actions: [
          // Sélecteur de langue
          PopupMenuButton<String>(
            icon: Text(
              language == 'fr' ? '🇫🇷' : language == 'wo' ? '🇸🇳' : '🇬🇧',
              style: const TextStyle(fontSize: 22),
            ),
            tooltip: 'Langue',
            color: AppTheme.darkGray,
            onSelected: (lang) =>
                ref.read(selectedLanguageProvider.notifier).state = lang,
            itemBuilder: (_) => const [
              PopupMenuItem(
                value: 'fr',
                child: Text('🇫🇷  Français', style: TextStyle(color: AppTheme.white)),
              ),
              PopupMenuItem(
                value: 'wo',
                child: Text('🇸🇳  Wolof', style: TextStyle(color: AppTheme.white)),
              ),
              PopupMenuItem(
                value: 'en',
                child: Text('🇬🇧  English', style: TextStyle(color: AppTheme.white)),
              ),
            ],
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: IndexedStack(index: selectedTab, children: screens),
      bottomNavigationBar: BottomNavigationBar(
        currentIndex: selectedTab,
        onTap: (i) => ref.read(selectedTabProvider.notifier).state = i,
        items: const [
          BottomNavigationBarItem(
            icon: Icon(Icons.map_outlined),
            activeIcon: Icon(Icons.map),
            label: 'Carte',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.chat_bubble_outline),
            activeIcon: Icon(Icons.chat_bubble),
            label: 'AgriBot',
          ),
          BottomNavigationBarItem(
            icon: Icon(Icons.eco_outlined),
            activeIcon: Icon(Icons.eco),
            label: 'Cultures',
          ),
        ],
      ),
    );
  }
}
