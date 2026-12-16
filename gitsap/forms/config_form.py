from django import forms

from gitsap.forms.base import ModelForm
from gitsap.models import Config


class ConfigForm(ModelForm):
    """
    One tab of the config page: the Config columns in that tab
    (see TABS), built from the current row. The view saves the result with
    Config.update(**form.cleaned_data), never form.save(), so each change
    adds a row and the old values stay in the history.

    Secret fields are never sent back to the browser: they render empty,
    and leaving one empty keeps the current value.

        form = ConfigForm(request.POST, instance=Config.current(), tab=ConfigForm.get_tab("email"))
    """

    # The config page's tabs, in nav order. Each tab is its own page and
    # saves only its own fields; inside a tab, fields are grouped into cards:
    # (card title, card description, [fields]).
    TABS = [
        {
            "slug": "general",
            "title": "General",
            "icon": "settings",
            "groups": [
                ("Instance", "How this gitsap instance names and links to itself.", ["instance_name", "app_url"]),
            ],
        },
        {
            "slug": "organization",
            "title": "Organization",
            "icon": "building-2",
            "groups": [
                (
                    "Organization",
                    "The organization running this instance, shown in the UI and emails.",
                    ["organization_name", "organization_description", "organization_website", "organization_email"],
                ),
                ("Branding", "", ["organization_logo"]),
            ],
        },
        {
            "slug": "sign-in",
            "title": "Sign-in",
            "icon": "log-in",
            "groups": [
                ("Access", "Who can sign in and create accounts.", ["allow_login", "allow_registration"]),
            ],
        },
        {
            "slug": "repositories",
            "title": "Repositories",
            "icon": "book",
            "groups": [
                ("Storage", "Where bare git repositories are kept on disk.", ["git_storage_path"]),
                ("SSH clone URLs", "Used to build the SSH clone URL shown on each repository.", ["ssh_host", "ssh_port", "ssh_user"]),
            ],
        },
        {
            "slug": "email",
            "title": "Email",
            "icon": "mail",
            "groups": [
                (
                    "SMTP server",
                    "Outgoing email. While the host is empty, emails are printed to the console instead.",
                    ["email_host", "email_port", "email_host_user", "email_host_password"],
                ),
                ("Connection", "", ["email_use_tls", "email_use_ssl", "email_timeout"]),
                ("Sender", "", ["default_from_email"]),
            ],
        },
        {
            "slug": "storage",
            "title": "Storage",
            "icon": "hard-drive",
            "groups": [
                ("Media storage", "Where uploaded files are kept. Switching does not move existing files.", ["media_storage"]),
                (
                    "S3",
                    "Used when media storage is S3. Works with AWS and S3-compatible services.",
                    [
                        "s3_bucket_name",
                        "s3_region",
                        "s3_endpoint_url",
                        "s3_access_key_id",
                        "s3_secret_access_key",
                        "s3_key_prefix",
                        "s3_use_path_style",
                        "s3_url_expiry",
                    ],
                ),
            ],
        },
    ]

    SECRET_FIELDS = ["email_host_password", "s3_secret_access_key"]

    class Meta:
        model = Config
        exclude = ["created_at"]
        labels = {
            "app_url": "App URL",
            "allow_login": "Allow sign-in",
            "allow_registration": "Allow registration",
            "ssh_host": "SSH host",
            "ssh_port": "SSH port",
            "ssh_user": "SSH user",
            "organization_logo": "Organization logo file",
            "git_storage_path": "Git storage path",
            "email_host": "SMTP host",
            "email_port": "SMTP port",
            "email_host_user": "SMTP username",
            "email_host_password": "SMTP password",
            "email_use_tls": "Use STARTTLS",
            "email_use_ssl": "Use SSL/TLS",
            "email_timeout": "Timeout (seconds)",
            "default_from_email": "Default sender",
            "s3_bucket_name": "S3 bucket",
            "s3_region": "S3 region",
            "s3_endpoint_url": "S3 endpoint URL",
            "s3_access_key_id": "S3 access key ID",
            "s3_secret_access_key": "S3 secret access key",
            "s3_key_prefix": "S3 key prefix",
            "s3_use_path_style": "Use path-style URLs",
            "s3_url_expiry": "Signed URL lifetime (seconds)",
        }
        help_texts = {
            "app_url": "Public base URL, no trailing slash. Used for clone URLs and links in emails.",
            "allow_login": "When off, only superusers can sign in.",
            "ssh_host": "Leave empty to use the host name from the app URL.",
            "organization_logo": "Name of the logo file in media storage, e.g. branding/logo.png.",
            "git_storage_path": "Must exist and be writable by gitsap. Changing it does not move existing repositories.",
            "default_from_email": 'For example: gitsap <noreply@example.com>.',
            "media_storage": "Filesystem uses MEDIA_ROOT; S3 uses the settings below.",
            "s3_endpoint_url": "For S3-compatible services such as MinIO or Cloudflare R2. Empty = AWS.",
            "s3_access_key_id": "Leave both keys empty to use boto3's default credentials.",
            "s3_key_prefix": 'Prefix for every object key, e.g. "media/". Empty = bucket root.',
            "s3_use_path_style": "Needed by MinIO and some other S3-compatible services.",
        }

    def __init__(self, *args, tab, **kwargs):
        super().__init__(*args, **kwargs)
        self.tab = tab
        # Only this tab's fields: the rest stay as they are when it's saved.
        names = [name for _, _, fields in tab["groups"] for name in fields]
        self.fields = {name: self.fields[name] for name in names}

        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                # Rendered inside a <div class="switch"> (see config/_field.html).
                widget.attrs["role"] = "switch"
            else:
                # Bootstrap 6 styles inputs, textareas and selects with form-control.
                widget.attrs["class"] = "form-control"
            if isinstance(widget, forms.Textarea):
                widget.attrs["rows"] = 3

        for name in self.secret_fields():
            field = self.fields[name]
            field.widget = forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"})
            field.required = False
            stored = bool(getattr(self.instance, name))
            field.help_text = "Stored. Leave empty to keep it." if stored else "Not set."

    def clean(self):
        cleaned = super().clean()
        # An empty secret means "keep the current one" (it's never shown).
        for name in self.secret_fields():
            if not cleaned.get(name):
                cleaned[name] = getattr(self.instance, name)
        return cleaned

    def secret_fields(self):
        return [name for name in self.SECRET_FIELDS if name in self.fields]

    def groups(self):
        """[(title, description, [bound fields])] for this tab, for the template."""
        return [(title, description, [self[name] for name in names]) for title, description, names in self.tab["groups"]]

    @classmethod
    def get_tab(cls, slug):
        """The tab with this slug, or None."""
        return next((tab for tab in cls.TABS if tab["slug"] == slug), None)
