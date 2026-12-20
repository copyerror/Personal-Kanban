from .models import SiteSetting

def site_setting(request):
    try:
        return {"site_setting": SiteSetting.load()}
    except Exception:
        return {"site_setting": SiteSetting(site_name="我的工作室")}

