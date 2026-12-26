// Solicitudes de autorización: autorizar (1), rechazar (2) o cancelar (3) con una nota, desde la lista o desde la solicitud
var auth=
{
    action(act=1,sys_guid)
    {
        var data=
        {
            uuid:sys_guid,
            act:act
        }
        var text_notas=document.getElementById("text_notas");

        if(!text_notas)
        {
            var r=prompt("Nota:");
            if(r==null)return;
        }
        else
        {
            var r=text_notas.value??"";
        }
        if(r.trim()=="")
        {
            if(text_notas)text_notas.focus();
            alert("Debe colocar una nota");
            return;
        }

        data["notas"]=r;
        
        InduxsoftCrudlModel.InvokeService(".", data,
            success => 
            { 
                window.location.reload();
            },
            failure => 
            { 
                alert(failure.message??failure);
            },
            "POST", false
        );
    }
}