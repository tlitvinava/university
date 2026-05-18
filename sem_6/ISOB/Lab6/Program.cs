using Microsoft.EntityFrameworkCore;

namespace Lab6;


class Program
{
	static void Main(string[] args)
	{
		bool isProtectedMode = true;

		using var context = new ApplicationDbContext();
		context.Database.EnsureCreated();

		if (!context.Users.Any())
		{
			context.Users.Add(new User { Username = "User", Password = "1234" });
			context.SaveChanges();
		}

		while (true)
		{
			Console.Write($"Текущий режим: ");
			Console.ForegroundColor = isProtectedMode ? ConsoleColor.Green : ConsoleColor.Yellow;
			Console.WriteLine(isProtectedMode ? "Защищённый." : "Незащищённый!");
			Console.ForegroundColor = ConsoleColor.Gray;
			Console.WriteLine("Меню:");
			Console.WriteLine("1 - Авторизоваться");
			Console.WriteLine("2 - Сделать SQL инъекцию");
            Console.WriteLine("3 - Сменить режим");
            Console.WriteLine("4 - Выход");
			Console.Write("Выберите вариант: ");
			var choice = Console.ReadLine();

			switch (choice)
			{
				case "1":
					Authorize(context, isProtectedMode);
					break;
				case "2":
					SqlInjection(context, isProtectedMode);
					break;
				case "3":
					isProtectedMode = !isProtectedMode;
					break;
				case "4":
					Console.WriteLine("Выход...");
					return;
				default:
					Console.WriteLine("Неверный выбор. Попробуйте снова.");
					break;
			}

			Console.WriteLine();
		}
	}

	static void Authorize(ApplicationDbContext context, bool isProtectedMode)
	{
		Console.Write("Введите имя пользователя: ");
		var username = Console.ReadLine();

		Console.Write("Введите пароль: ");
		var password = Console.ReadLine();

		if (isProtectedMode)
		{
			var user = context.Users.FirstOrDefault(u => u.Username == username && u.Password == password);
			if (user != null)
			{
				Console.WriteLine("Авторизация успешна!");
			}
			else
			{
				Console.WriteLine("Неверные имя пользователя или пароль.");
			}
		}
		else
		{

			var users = context.Users.FromSqlRaw(
				$"SELECT * FROM Users WHERE Username = '{username}' AND Password = '{password}'").ToList();

			if (users.Count != 0)
			{
				Console.WriteLine("Авторизация успешна!");
			}
			else
			{
				Console.WriteLine("Неверные имя пользователя или пароль.");
			}
		}
	}

	static void SqlInjection(ApplicationDbContext context, bool isProtectedMode)
	{
		Console.WriteLine("Попытка выполнить SQL инъекцию...");
		string username = "Wrong_UserName";
		string password = "' OR 1=1 --";


		if (isProtectedMode)
		{
			var user = context.Users.FirstOrDefault(u => u.Username == username && u.Password == password);
			if (user != null)
			{
				Console.WriteLine("Авторизация успешна (Но инъекция не сработала).");
			}
			else
			{
				Console.WriteLine("Неверные имя пользователя или пароль.");
			}
		}
		else
		{
			var sophisticatedSql = $"SELECT * FROM Users WHERE Username = '{username}' AND Password = '{password}'";
            Console.WriteLine($"Итоговый запрос: {sophisticatedSql}");

            var users = context.Users.FromSqlRaw(sophisticatedSql).ToList();

			if (users.Count != 0)
			{
				Console.WriteLine("Авторизация успешна (SQL инъекция сработала!).");
			}
			else
			{
				Console.WriteLine("Неверные имя пользователя или пароль.");
			}
		}
	}
}
