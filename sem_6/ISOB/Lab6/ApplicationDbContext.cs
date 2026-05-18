using Microsoft.EntityFrameworkCore;

namespace Lab6;

public class ApplicationDbContext : DbContext
{
	public DbSet<User> Users { get; set; }

	protected override void OnConfiguring(DbContextOptionsBuilder optionsBuilder)
	{
		optionsBuilder.UseSqlite("Data Source=app.db");
	}
}
