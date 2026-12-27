from pathlib import Path
import shutil

file_path = Path("app/api/tms.py")

# Read the existing file
content = file_path.read_text(encoding="utf-8")

# Create a backup before making changes
backup_path = Path("app/api/tms.py.backup")
shutil.copy2(file_path, backup_path)

# Identify the section to move
start_marker = "# Tenant / Sandbox Authentication"
end_marker = "# NDR Operations"

if start_marker not in content or end_marker not in content:
    print("ERROR: Could not find the expected section markers.")
    raise SystemExit(1)

start = content.index(start_marker)
end = content.index(end_marker, start)

# Extract the complete Sandbox section
sandbox_section = content[start:end]

# Remove it from its current position
corrected_content = content[:start] + content[end:]

# Verify both parent classes exist before moving the child class
ndr_position = corrected_content.find("class NDROperationsClient")
customer_position = corrected_content.find("class CustomerOperationsClient")

if ndr_position == -1 or customer_position == -1:
    print("ERROR: Parent classes not found.")
    raise SystemExit(1)

# Add the Sandbox section at the bottom
corrected_content = corrected_content.rstrip() + "\n\n\n" + sandbox_section.strip() + "\n"

# Save the corrected file
file_path.write_text(corrected_content, encoding="utf-8")

print("SUCCESS: SandboxTMSClient moved to the bottom.")
print("Backup created:", backup_path)