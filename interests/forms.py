from django import forms
from .models import Channel, InterestItem, Tag
class InterestForm(forms.ModelForm):
    url=forms.URLField(label="链接",required=False,max_length=2048,assume_scheme="https")
    tags_text=forms.CharField(label="标签",required=False)
    channel_name=forms.CharField(label="渠道名称",required=False,max_length=40)
    class Meta:
        model=InterestItem; fields=["item_type","title","url","summary","is_archived"]
        labels={"title":"名称","summary":"简介"}
        widgets={"summary":forms.Textarea(attrs={"rows":3}),"is_archived":forms.CheckboxInput(attrs={"class":"form-check-input"})}
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        for f in self.fields.values(): f.widget.attrs.setdefault("class","form-control")
        self.fields["item_type"].widget.attrs["class"]="form-select"
        self.fields["item_type"].choices=InterestItem.TYPES
        self.fields["item_type"].initial="person"
        if self.instance.pk:
            self.fields["tags_text"].initial=", ".join(self.instance.tags.values_list("name",flat=True))
            self.fields["channel_name"].initial=self.instance.channel.name if self.instance.channel else ""
    def save(self,commit=True):
        obj=super().save(commit=False)
        name=self.cleaned_data.get("channel_name","").strip()
        obj.channel=Channel.objects.get_or_create(name=name)[0] if name else None
        if obj.pk and "summary" in self.changed_data: obj.summary_edited=True
        if commit: obj.save()
        if commit:
            tags=[]
            for raw in self.cleaned_data.get("tags_text","").split(","):
                raw=raw.strip()
                if raw: tag,_=Tag.objects.get_or_create(normalized_name=__import__("interests.models",fromlist=["normalize_tag"]).normalize_tag(raw),defaults={"name":raw}); tags.append(tag)
            obj.tags.set(tags)
        return obj
