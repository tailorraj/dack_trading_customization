import frappe
from frappe.model.naming import make_autoname
from frappe.utils.file_manager import get_files_path
import os

def rename_file_before_insert(doc, method=None):
    if doc.attached_to_doctype not in get_valid_doctypes():
        return
    field_name = clear_custom_field_name(getattr(doc, "attached_to_field", ""))
    """Doc Event: File.before_insert
    """
    try:
        dt = getattr(doc, "attached_to_doctype", None)
        if not dt:
            return
        
        original = getattr(doc, "file_name", None)
        original_url = getattr(doc, "file_url", None)
        if not original or not original_url:
            return
        
        #Rename the file
        new_name = rename_file(field_name,doc.attached_to_name, original_url)

        #Prepare paths
        is_private = original_url.startswith("/private/files")
        base_path = get_files_path(is_private=is_private)
        old_path = os.path.join(base_path, os.path.basename(original_url))
        new_path = os.path.join(base_path, new_name)
        
        if new_name != original:
            doc.file_name = new_name
            if os.path.exists(old_path):
                try:
                    os.rename(old_path, new_path)
                except Exception as e:
                    frappe.log_error("Physical rename failed", str(e))
            else:
                frappe.log_error("Physical file not found, using metadata rename only", original)

            doc.file_url = f"/private/files/{new_name}" if is_private else f"/files/{new_name}"
    except Exception as e:
        # Never block uploads due to naming issues
        frappe.log_error("File.before_insert rename failed: " + str(e))

def clear_custom_field_name(field_name):
    if field_name.startswith("custom_"):
        return field_name[7:]
    return field_name

def rename_file(field_name, attached_to_name=None, original_filename=None):
    """Renames a file based on the field name and attached document name.

    Example:
        field_name = "profile_picture"
        attached_to_name = "john_doe"
        original_filename = "mypic.png"
        → "profile_picture_john_doe.png"
    """
    if not original_filename:
        return original_filename
    
    name_part, ext_part = os.path.splitext(original_filename)
    parts = [field_name]
    
    
    if attached_to_name:
        #replace space with underscore and remove special characters
        attached_to_name = "".join(c if c.isalnum() or c == '_' else '_' for c in attached_to_name.replace(" ", "_"))
        parts.append(attached_to_name)

    new_name = "_".join(parts) + ext_part
    return new_name

def get_valid_doctypes():
    valid_doctypes = frappe.db.sql("""
    select doctype_name from `tabDoctype List` 
    """, as_dict=True)
    return [d.doctype_name for d in valid_doctypes]