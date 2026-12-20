import re
from django.db import models

def normalize_tag(name): return re.sub(r"\s+", " ", name.strip()).casefold()
class Tag(models.Model):
    name=models.CharField("标签",max_length=60)
    normalized_name=models.CharField(max_length=60,unique=True,editable=False)
    created_at=models.DateTimeField(auto_now_add=True)
    def save(self,*a,**kw): self.name=re.sub(r"\s+"," ",self.name.strip()); self.normalized_name=normalize_tag(self.name); super().save(*a,**kw)
    def __str__(self): return self.name
class Channel(models.Model):
    name=models.CharField("渠道名称",max_length=40,unique=True)
    position=models.PositiveIntegerField(default=0)
    created_at=models.DateTimeField(auto_now_add=True)
    class Meta: ordering=["position","id"]
    def __str__(self): return self.name
class InterestItem(models.Model):
    TYPES=[("person","关注的人"),("article","文章"),("course","课程"),("github","代码项目")]
    item_type=models.CharField("类型",max_length=16,choices=TYPES)
    title=models.CharField("标题",max_length=200)
    url=models.URLField("链接",blank=True,max_length=2048)
    summary=models.TextField("简介/用途",blank=True)
    notes=models.TextField("个人备注",blank=True)
    summary_edited=models.BooleanField(default=False,editable=False)
    tags=models.ManyToManyField(Tag,related_name="items",blank=True)
    channel=models.ForeignKey(Channel,related_name="items",null=True,blank=True,on_delete=models.PROTECT)
    is_archived=models.BooleanField("已归档",default=False)
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    def __str__(self): return self.title
class GitHubRepository(models.Model):
    item=models.OneToOneField(InterestItem,related_name="github",on_delete=models.CASCADE)
    full_name=models.CharField(max_length=200,unique=True,db_index=True)
    html_url=models.URLField(max_length=2048); description=models.TextField(blank=True); stargazers_count=models.PositiveIntegerField(default=0)
    latest_commit_at=models.DateTimeField(null=True,blank=True); pushed_at=models.DateTimeField(null=True,blank=True)
    topics=models.JSONField(default=list,blank=True); primary_language=models.CharField(max_length=100,blank=True)
    license_name=models.CharField(max_length=120,blank=True); default_branch=models.CharField(max_length=120,blank=True)
    last_synced_at=models.DateTimeField(null=True,blank=True); last_attempted_at=models.DateTimeField(null=True,blank=True); last_sync_error=models.TextField(blank=True)
