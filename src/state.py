def get_param(ssm, name):
    try:
        return ssm.get_parameter(Name=name)["Parameter"]["Value"]
    except ssm.exceptions.ParameterNotFound:
        return None


def put_param(ssm, name, value):
    ssm.put_parameter(Name=name, Value=value, Type="String", Overwrite=True)
