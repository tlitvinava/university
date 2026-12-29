import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../auth.dart';
import 'admin_screen.dart';
import 'goals_tab.dart';
import 'lobby_screen.dart';
import 'profile_screen.dart';
import 'reviews_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final isAdmin = context.watch<AuthService>().isAdmin;
    final tabs = <Widget>[
      const GoalsTab(),
      const LobbyTab(),
      const ReviewsTab(),
      const ProfileTab(),
      if (isAdmin) const AdminTab(),
    ];

    return Scaffold(
      body: IndexedStack(index: _index, children: tabs),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          const NavigationDestination(icon: Icon(Icons.flag), label: 'Цели'),
          const NavigationDestination(icon: Icon(Icons.groups), label: 'Лобби'),
          const NavigationDestination(icon: Icon(Icons.rate_review), label: 'Проверки'),
          const NavigationDestination(icon: Icon(Icons.person), label: 'Профиль'),
          if (isAdmin)
            const NavigationDestination(icon: Icon(Icons.admin_panel_settings), label: 'Админ'),
        ],
      ),
    );
  }
}
