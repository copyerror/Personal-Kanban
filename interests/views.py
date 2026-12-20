from django.db.models import Count,Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404,redirect,render
from django.urls import reverse
from django.views.decorators.http import require_POST
from urllib.parse import urlsplit
from .forms import InterestForm
from .models import Channel,InterestItem,Tag

def _interest_list_redirect(request,fallback="active"):
    query=request.POST.get("return_query","").strip()
    if not query:
        referer=urlsplit(request.META.get("HTTP_REFERER", ""))
        if referer.path==reverse("interest_list") and (not referer.netloc or referer.netloc==request.get_host()): query=referer.query
    url=reverse("interest_list")
    return redirect(f"{url}?{query}" if query else f"{url}?type={fallback}")

def interest_list(request):
    qs=InterestItem.objects.select_related("channel").prefetch_related("tags").order_by("-updated_at"); kind=request.GET.get("type","active"); q=request.GET.get("q","").strip(); tags=request.GET.getlist("tag"); channel=request.GET.get("channel",""); view_mode=request.GET.get("view","cards")
    if kind=="archived": qs=qs.filter(is_archived=True)
    elif kind in dict(InterestItem.TYPES): qs=qs.filter(item_type=kind,is_archived=False)
    else: qs=qs.filter(is_archived=False)
    if q: qs=qs.filter(Q(title__icontains=q)|Q(url__icontains=q)|Q(summary__icontains=q)|Q(notes__icontains=q)|Q(tags__name__icontains=q)|Q(channel__name__icontains=q))
    if channel: qs=qs.filter(channel_id=channel)
    for tag in tags: qs=qs.filter(tags__normalized_name=tag)
    counts=dict(InterestItem.objects.filter(is_archived=False).values_list("item_type").annotate(n=Count("id")))
    return render(request,"interests/list.html",{"items":qs.distinct(),"tags":Tag.objects.all().order_by("name"),"channels":Channel.objects.annotate(item_count=Count("items")).all(),"kind":kind,"q":q,"channel":channel,"view_mode":view_mode,"selected_tags":tags,"counts":counts,"archived_count":InterestItem.objects.filter(is_archived=True).count()})
def interest_form(request,pk=None):
    obj=get_object_or_404(InterestItem,pk=pk) if pk else None; form=InterestForm(request.POST or None,instance=obj)
    if request.method=="POST" and form.is_valid():
        item=form.save()
        if request.POST.get("action")=="save":
            return JsonResponse({"ok":True,"edit_url":reverse("interest_edit",args=[item.pk])})
        return redirect("interest_list")
    if request.method=="POST" and request.POST.get("action")=="save": return JsonResponse({"ok":False,"errors":[str(e) for values in form.errors.values() for e in values]},status=422)
    return render(request,"interests/form.html",{"form":form,"title":"编辑收藏" if obj else "新建收藏"})
@require_POST
def interest_delete(request,pk):
    get_object_or_404(InterestItem,pk=pk).delete()
    return _interest_list_redirect(request)
@require_POST
def interest_batch_delete(request):
    ids=request.POST.getlist("selected_items")
    if ids: InterestItem.objects.filter(pk__in=ids).delete()
    return _interest_list_redirect(request,request.POST.get("type","active"))
@require_POST
def interest_archive(request,pk):
    item=get_object_or_404(InterestItem,pk=pk); item.is_archived=request.POST.get("action")!="restore"; item.save(update_fields=["is_archived","updated_at"]); return _interest_list_redirect(request)
@require_POST
def channel_rename(request,pk):
    item=get_object_or_404(Channel,pk=pk); name=request.POST.get("name","").strip()
    if not name:return JsonResponse({"ok":False,"error":"请输入渠道名称"},status=422)
    if Channel.objects.exclude(pk=pk).filter(name=name).exists():return JsonResponse({"ok":False,"error":"该渠道已存在"},status=422)
    item.name=name;item.save(update_fields=["name"]);return JsonResponse({"ok":True,"name":name,"slug":str(item.pk)})
@require_POST
def channel_delete(request,pk):
    item=get_object_or_404(Channel,pk=pk); count=item.items.count()
    if count:return JsonResponse({"ok":False,"error":f"该渠道下还有 {count} 个关注的人"},status=409)
    slug=str(item.pk);item.delete();return JsonResponse({"ok":True,"slug":slug})
