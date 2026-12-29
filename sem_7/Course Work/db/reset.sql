-- reset.sql — очистка данных (справочники event_types и goal_categories сохраняются)
TRUNCATE TABLE users, profiles, goals, roadmaps, tasks, reports, attachments,
             lobbies, lobby_members, partnerships, reviews, rating_events, cups,
             audit_events RESTART IDENTITY CASCADE;
