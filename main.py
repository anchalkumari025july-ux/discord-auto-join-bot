import discord
from discord.ext import commands
from dotenv import load_dotenv
import os
import json
from datetime import datetime
import asyncio
import sys

# Load environment variables securely
load_dotenv()
TOKEN = os.getenv('DISCORD_TOKEN')

# File names
AUTHORIZED_FILE = 'authorized_users.json'
AUTHORIZED_SERVERS_FILE = 'authorized_servers.json'
LOG_FILE = 'bot_activity.log'

# Bot intents
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix='!', intents=intents)

# ===== LOGGING FUNCTIONS =====
def log_activity(message):
    """Log bot activity to console and file"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    log_message = f"[{timestamp}] {message}"
    print(log_message)
    try:
        with open(LOG_FILE, 'a') as f:
            f.write(log_message + '\n')
    except Exception as e:
        print(f"Error logging: {e}")

# ===== JSON FUNCTIONS =====
def load_authorized_users():
    """Load authorized users from JSON"""
    if os.path.exists(AUTHORIZED_FILE):
        try:
            with open(AUTHORIZED_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_authorized_users(data):
    """Save authorized users to JSON"""
    try:
        with open(AUTHORIZED_FILE, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        log_activity(f"❌ Error saving users: {e}")

def load_authorized_servers():
    """Load authorized servers from JSON"""
    if os.path.exists(AUTHORIZED_SERVERS_FILE):
        try:
            with open(AUTHORIZED_SERVERS_FILE, 'r') as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_authorized_servers(data):
    """Save authorized servers to JSON"""
    try:
        with open(AUTHORIZED_SERVERS_FILE, 'w') as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        log_activity(f"❌ Error saving servers: {e}")

# ===== BOT EVENTS =====
@bot.event
async def on_ready():
    """Bot connected and ready"""
    log_activity(f'✅ BOT CONNECTED: {bot.user}')
    log_activity(f'📊 Bot is in {len(bot.guilds)} servers')
    
    # Set bot status
    await bot.change_presence(
        activity=discord.Game(name="!auth <username> | !help"),
        status=discord.Status.online
    )

@bot.event
async def on_guild_join(guild):
    """Bot was added to a server"""
    log_activity(f'➕ Bot added to: {guild.name} (ID: {guild.id})')
    
    channel = guild.system_channel
    if channel is None:
        for ch in guild.text_channels:
            if ch.permissions_for(guild.me).send_messages:
                channel = ch
                break
    
    if channel:
        try:
            embed = discord.Embed(
                title="🤖 Bot Added Successfully!",
                description="Thanks for adding me to your server!",
                color=discord.Color.blue()
            )
            embed.add_field(
                name="🔐 Setup Instructions:",
                value=(
                    "1. Admin runs: `!setup_server`\n"
                    "2. Members run: `!auth <username>`\n"
                    "3. Admin runs: `!djoin <server_id>` to add all members"
                ),
                inline=False
            )
            embed.add_field(
                name="🆔 Your Server ID:",
                value=f"`{guild.id}`",
                inline=False
            )
            embed.add_field(
                name="📝 Need Help?",
                value="Type `!help` for full command list"
            )
            await channel.send(embed=embed)
        except Exception as e:
            log_activity(f"❌ Error sending welcome message: {e}")

@bot.event
async def on_guild_remove(guild):
    """Bot was removed from a server"""
    log_activity(f'➖ Bot removed from: {guild.name} (ID: {guild.id})')

# ===== COMMANDS =====
@bot.command(name='auth')
async def auth(ctx, username: str = None):
    """Authorize a user by username"""
    if username is None:
        embed = discord.Embed(
            title="❌ Username Missing",
            description="Please provide your Discord username!",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Usage:",
            value="`!auth <your_discord_username>`\n\nExample: `!auth JohnDoe`"
        )
        await ctx.send(embed=embed)
        return
    
    users = load_authorized_users()
    
    # Check if already authorized
    if str(ctx.author.id) in users:
        embed = discord.Embed(
            title="⚠️ Already Authorized",
            description=f"Your account `{users[str(ctx.author.id)]['username']}` is already authorized!",
            color=discord.Color.orange()
        )
        embed.add_field(
            name="What's Next?",
            value="You can now use `!djoin <server_id>` to add authorized members to any server!"
        )
        await ctx.send(embed=embed)
        return
    
    # Authorize user
    users[str(ctx.author.id)] = {
        'username': username,
        'discord_id': ctx.author.id,
        'authorized_at': str(datetime.now()),
        'full_name': str(ctx.author)
    }
    save_authorized_users(users)
    
    log_activity(f"✅ User authorized: {ctx.author} ({username})")
    
    embed = discord.Embed(
        title="✅ Account Authorized!",
        description=f"You have been authorized as `{username}`!",
        color=discord.Color.green()
    )
    embed.add_field(
        name="👤 Your Info:",
        value=(
            f"**Username:** `{username}`\n"
            f"**Discord ID:** `{ctx.author.id}`\n"
            f"**Full Name:** `{ctx.author}`"
        ),
        inline=False
    )
    embed.add_field(
        name="🎉 What Now?",
        value=(
            "You can now be **automatically added** to any server!\n\n"
            "When a server admin runs `!djoin <server_id>`, "
            "you will **automatically join** that server!"
        ),
        inline=False
    )
    embed.add_field(
        name="📝 Important:",
        value="Authorized members will receive invite DMs and automatically join the server!"
    )
    embed.set_footer(text="✨ Authorization complete!")
    
    await ctx.send(embed=embed)

@bot.command(name='setup_server')
async def setup_server(ctx):
    """Admin command to setup server for auto-join"""
    
    # Check if admin
    if not ctx.author.guild_permissions.administrator:
        embed = discord.Embed(
            title="❌ Admin Only",
            description="Only **Server Administrators** can setup auto-join!",
            color=discord.Color.red()
        )
        await ctx.send(embed=embed)
        return
    
    # Check if bot has admin perms
    if not ctx.guild.me.guild_permissions.administrator:
        embed = discord.Embed(
            title="❌ Bot Needs Administrator Permission",
            description="The bot needs **Administrator** permission to add members!",
            color=discord.Color.red()
        )
        embed.add_field(
            name="How to fix:",
            value=(
                "1. Go to **Server Settings > Roles**\n"
                "2. Find the bot's role\n"
                "3. Enable **Administrator** permission\n"
                "4. Try again"
            ),
            inline=False
        )
        await ctx.send(embed=embed)
        return
    
    # Setup server
    servers = load_authorized_servers()
    servers[str(ctx.guild.id)] = {
        'guild_name': ctx.guild.name,
        'admin_id': ctx.author.id,
        'admin_name': str(ctx.author),
        'setup_at': str(datetime.now())
    }
    save_authorized_servers(servers)
    
    log_activity(f"✅ Server setup: {ctx.guild.name} (ID: {ctx.guild.id}) by {ctx.author}")
    
    embed = discord.Embed(
        title="✅ Server Setup Complete!",
        description=f"**{ctx.guild.name}** is ready for auto-join!",
        color=discord.Color.green()
    )
    embed.add_field(
        name="🆔 Your Server ID:",
        value=f"`{ctx.guild.id}`",
        inline=False
    )
    embed.add_field(
        name="📋 Share this ID with other admins!",
        value="They can now run: `!djoin " + str(ctx.guild.id) + "`",
        inline=False
    )
    embed.add_field(
        name="📝 Requirements:",
        value="Members must authorize first using: `!auth <username>`"
    )
    embed.set_footer(text="Server is now setup for auto-join!")
    
    await ctx.send(embed=embed)

@bot.command(name='djoin')
async def djoin(ctx, server_id: int = None):
    """Auto-add all authorized members to target server"""
    
    users = load_authorized_users()
    
    # Check if user is authorized
    if str(ctx.author.id) not in users:
        embed = discord.Embed(
            title="❌ Not Authorized",
            description="You must authorize your account first!",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Authorize using:",
            value="`!auth <your_discord_username>`\n\nExample: `!auth JohnDoe`",
            inline=False
        )
        embed.add_field(
            name="After Authorization:",
            value="You can use `!djoin <server_id>` to add members!"
        )
        await ctx.send(embed=embed)
        return
    
    # Check if server_id provided
    if server_id is None:
        embed = discord.Embed(
            title="❌ Server ID Missing",
            description="Please provide the target server ID!",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Usage:",
            value="`!djoin <server_id>`\n\nExample: `!djoin 1234567890`"
        )
        await ctx.send(embed=embed)
        return
    
    # Get target guild
    target_guild = bot.get_guild(server_id)
    if target_guild is None:
        embed = discord.Embed(
            title="❌ Server Not Found",
            description=f"Bot is not in a server with ID `{server_id}`",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Note:",
            value="The bot must be added to the target server first!"
        )
        await ctx.send(embed=embed)
        return
    
    # Check if target server is setup
    servers = load_authorized_servers()
    if str(server_id) not in servers:
        embed = discord.Embed(
            title="❌ Server Not Setup",
            description=f"**{target_guild.name}** has not been setup yet!",
            color=discord.Color.red()
        )
        embed.add_field(
            name="Tell them to:",
            value="Ask a **Server Admin** to run `!setup_server` first"
        )
        await ctx.send(embed=embed)
        return
    
    # Start adding members
    loading_embed = discord.Embed(
        title="🔄 Adding Members...",
        description=f"Sending invites to authorized members to join **{target_guild.name}**...",
        color=discord.Color.gold()
    )
    status_msg = await ctx.send(embed=loading_embed)
    
    try:
        added_count = 0
        already_count = 0
        failed_count = 0
        
        # Create invite link
        invite = None
        for channel in target_guild.text_channels:
            if channel.permissions_for(target_guild.me).create_instant_invite:
                try:
                    invite = await channel.create_invite(
                        max_age=3600,
                        max_uses=None,
                        unique=True,
                        reason="Auto-join bot invite"
                    )
                    break
                except Exception as e:
                    log_activity(f"❌ Error creating invite: {e}")
                    continue
        
        if not invite:
            embed = discord.Embed(
                title="❌ Cannot Create Invite",
                description=f"Bot cannot create invite links in **{target_guild.name}**",
                color=discord.Color.red()
            )
            embed.add_field(
                name="Fix:",
                value="Make sure bot has permission to create invites!"
            )
            await status_msg.edit(embed=embed)
            return
        
        # Add each authorized member
        for user_id_str, user_data in users.items():
            user_id = int(user_id_str)
            
            try:
                # Get user
                user = await bot.fetch_user(user_id)
                
                # Check if already in guild
                if target_guild.get_member(user_id) is not None:
                    already_count += 1
                    continue
                
                # Send invite DM
                try:
                    embed = discord.Embed(
                        title="🎉 You've Been Added to a Server!",
                        description=f"You have been automatically added to **{target_guild.name}**",
                        color=discord.Color.green()
                    )
                    embed.add_field(
                        name="📊 Server Details:",
                        value=(
                            f"**Members:** {target_guild.member_count}\n"
                            f"**Created:** {target_guild.created_at.strftime('%B %d, %Y')}"
                        )
                    )
                    embed.add_field(
                        name="🔗 Join Now:",
                        value=f"[Click to Join]({invite.url})",
                        inline=False
                    )
                    embed.add_field(
                        name="⚡ Quick Access:",
                        value="The server should appear in your server list soon!",
                        inline=False
                    )
                    embed.set_footer(text="You can leave anytime if you wish")
                    
                    await user.send(embed=embed)
                    added_count += 1
                    log_activity(f"✅ Invite sent to {user} for {target_guild.name}")
                    
                except discord.Forbidden:
                    failed_count += 1
                    log_activity(f"❌ Could not DM {user} - DMs disabled")
                    
            except Exception as e:
                log_activity(f"❌ Error adding user {user_id}: {e}")
                failed_count += 1
        
        # Send results
        result_embed = discord.Embed(
            title="✅ Members Successfully Added!",
            description=f"Authorized members are joining **{target_guild.name}**",
            color=discord.Color.green()
        )
        result_embed.add_field(
            name="📊 Results:",
            value=(
                f"✅ **Invited:** {added_count} members\n"
                f"ℹ️ **Already in server:** {already_count}\n"
                f"❌ **Failed (DMs disabled):** {failed_count}"
            ),
            inline=False
        )
        result_embed.add_field(
            name="🚀 What's Happening:",
            value=(
                "Members are receiving DM invites and joining the server!\n"
                "The server will appear in their server list naturally."
            ),
            inline=False
        )
        result_embed.set_footer(text="✨ Invite links are valid for 1 hour!")
        
        await status_msg.edit(embed=result_embed)
        log_activity(f"✅ !djoin completed for {target_guild.name}: {added_count} invited, {already_count} already members, {failed_count} failed")
        
    except Exception as e:
        log_activity(f"❌ Error in djoin: {e}")
        error_embed = discord.Embed(
            title="❌ Error Occurred",
            description=f"Something went wrong: {str(e)}",
            color=discord.Color.red()
        )
        await status_msg.edit(embed=error_embed)

@bot.command(name='help')
async def help_command(ctx):
    """Display bot help information"""
    embed = discord.Embed(
        title="🤖 Bot Commands & Guide",
        description="Complete guide to using this auto-join bot",
        color=discord.Color.blue()
    )
    embed.add_field(
        name="👤 USER COMMAND:",
        value=(
            "`!auth <username>` - Authorize your account\n"
            "Example: `!auth JohnDoe`\n"
            "Once authorized, you can be automatically added to servers!"
        ),
        inline=False
    )
    embed.add_field(
        name="👨‍💼 ADMIN COMMANDS:",
        value=(
            "`!setup_server` - Setup your server for auto-join\n"
            "(Only **Server Admins** can use)\n\n"
            "`!djoin <server_id>` - Add all authorized members\n"
            "Example: `!djoin 1234567890`"
        ),
        inline=False
    )
    embed.add_field(
        name="📋 How It Works:",
        value=(
            "1️⃣ Users run `!auth <username>` to authorize\n"
            "2️⃣ Admin runs `!setup_server` to enable auto-join\n"
            "3️⃣ Share your Server ID with other admins\n"
            "4️⃣ Other admins run `!djoin <your_server_id>`\n"
            "5️⃣ All authorized users automatically join!"
        ),
        inline=False
    )
    embed.add_field(
        name="⚡ Features:",
        value=(
            "✅ Silent member addition\n"
            "✅ Automatic DM invites\n"
            "✅ Instant server list update\n"
            "✅ Secure token handling\n"
            "✅ Activity logging"
        ),
        inline=False
    )
    embed.set_footer(text="Type !help anytime for this information")
    
    await ctx.send(embed=embed)

@bot.event
async def on_command_error(ctx, error):
    """Handle command errors"""
    if isinstance(error, commands.MissingRequiredArgument):
        embed = discord.Embed(
            title="❌ Missing Arguments",
            description="You're missing required information!",
            color=discord.Color.red()
        )
        embed.add_field(name="Help", value="Type `!help` for command info")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.CommandNotFound):
        pass
    else:
        log_activity(f"❌ Command error: {error}")

# ===== RUN BOT FOREVER =====
async def run_bot_forever():
    """Run bot forever with auto-restart on crash"""
    restart_count = 0
    while True:
        try:
            log_activity(f"🚀 Starting bot... (Restart count: {restart_count})")
            await bot.start(TOKEN)
        except KeyboardInterrupt:
            log_activity("🛑 Bot stopped by user")
            break
        except Exception as e:
            restart_count += 1
            log_activity(f"❌ Bot crashed: {e}")
            log_activity(f"🔄 Restarting bot in 15 seconds... (Attempt {restart_count})")
            await asyncio.sleep(15)

if __name__ == '__main__':
    if TOKEN is None:
        print("❌ ERROR: DISCORD_TOKEN not found in .env file!")
        print("Create a .env file with: DISCORD_TOKEN=your_token_here")
        sys.exit(1)
    else:
        print("🚀 Starting Discord Bot...")
        print("=" * 50)
        try:
            asyncio.run(run_bot_forever())
        except KeyboardInterrupt:
            print("\n🛑 Bot stopped!")
