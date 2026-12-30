---
name: OneDrive or SharePoint
access: connector
connector: Microsoft 365
connect: Included in the Microsoft 365 connector. Allow the "upload file" and "create folder" tools.
---
## save
Save it with `sharepoint_upload_file` in the folder "{{agency.short_name}} Assistant", in a subfolder for this kind of work. Save text as a .docx or .html file. Return the link. Never change who a file is shared with.

## find
Search with `sharepoint_search`, then open files with `read_resource`.
